from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.db.models import Q, Count
from django.db.models.functions import TruncDay
from django.utils import timezone
from datetime import timedelta
from django.http import HttpResponse
import csv

from .models import User, AuditLog, Artwork
from .tokens import email_token
from .serializers import UserSerializer, AuditLogSerializer, ArtworkSerializer


# ✅ API ENDPOINTS

class RegisterView(APIView):
    def post(self, request):
        email = request.data.get('email')
        username = request.data.get('username')
        password = request.data.get('password')
        
        if User.objects.filter(email=email).exists():
            return Response({"error": "Email already registered"}, status=400)
            
        user = User.objects.create_user(email=email, username=username, password=password)
        user.is_active = False 
        user.save()

        uid = urlsafe_base64_encode(force_bytes(user.id))
        token = email_token.make_token(user)
        link = f"http://127.0.0.1:8000/verify/{uid}/{token}/" # Root level link

        send_mail('Verify Email', f'Link: {link}', 'test@gmail.com', [user.email])
        return Response({"msg": "Check terminal for verification link"})


class LoginView(APIView):
    def post(self, request):
        identifier = request.data.get('email', '').strip()
        password = request.data.get('password', '').strip()
        
        user = User.objects.filter(Q(email__iexact=identifier) | Q(username__iexact=identifier)).first()
        
        if user and user.check_password(password):
            if not user.is_verified:
                return Response({"error": "Verify email first"}, status=403)
            return Response({"msg": "Login success", "role": user.role})
        return Response({"error": "Invalid credentials"}, status=401)


# ✅ ADMIN API ENDPOINTS

class IsAdminUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and (request.user.role == 'admin' or request.user.is_staff)

class AdminUserListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        query = request.GET.get('q', '')
        role = request.GET.get('role', '')
        active = request.GET.get('active', '')

        users = User.objects.all().order_by('-date_joined')

        if query:
            users = users.filter(Q(email__icontains=query) | Q(username__icontains=query))
        
        if role:
            users = users.filter(role=role)
        
        if active:
            is_active = active.lower() == 'true'
            users = users.filter(is_active=is_active)

        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

class AdminUserActionView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        user = User.objects.get(pk=pk)
        action = request.data.get('action')
        value = request.data.get('value')
        
        details = ""
        action_type = ""

        if action == 'role':
            old_role = user.role
            user.role = value
            action_type = 'ROLE_CHANGE'
            details = f"Changed role from {old_role} to {value}"
        elif action == 'status':
            old_status = "Active" if user.is_active else "Inactive"
            user.is_active = value.lower() == 'true'
            new_status = "Active" if user.is_active else "Inactive"
            action_type = 'STATUS_TOGGLE'
            details = f"Changed status from {old_status} to {new_status}"
        
        user.save()

        AuditLog.objects.create(
            admin=request.user,
            target_user_email=user.email,
            action_type=action_type,
            details=details
        )

        return Response({"msg": "User updated successfully"})

    def delete(self, request, pk):
        user = User.objects.get(pk=pk)
        email = user.email
        user.delete()

        AuditLog.objects.create(
            admin=request.user,
            target_user_email=email,
            action_type='USER_DELETE',
            details=f"Deleted user account: {email}"
        )

        return Response({"msg": "User deleted successfully"})

class AdminAuditLogView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        logs = AuditLog.objects.all()[:50] # Last 50 logs
        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)

class DashboardStatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        verified_users = User.objects.filter(is_verified=True).count()
        unverified_users = User.objects.filter(is_verified=False).count()

        # Registration Trend Data (Last 7 Days)
        end_date = timezone.now()
        start_date = end_date - timedelta(days=7)
        reg_counts = User.objects.filter(date_joined__gte=start_date) \
            .annotate(day=TruncDay('date_joined')) \
            .values('day') \
            .annotate(count=Count('id')) \
            .order_by('day')

        # Format for Chart.js
        chart_data = []
        for i in range(7):
            day = (start_date + timedelta(days=i + 1)).date()
            count = 0
            for r in reg_counts:
                if r['day'].date() == day:
                    count = r['count']
                    break
            chart_data.append({"day": day.strftime('%b %d'), "count": count})
        
        return Response({
            "total": total_users,
            "active": active_users,
            "verified": verified_users,
            "pending": unverified_users,
            "chart_data": chart_data
        })

class ExportUsersCSVView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="users_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['ID', 'Username', 'Email', 'Role', 'Active', 'Verified', 'Joined'])
        
        users = User.objects.all().values_list('id', 'username', 'email', 'role', 'is_active', 'is_verified', 'date_joined')
        for user in users:
            writer.writerow(user)
            
        return response

class AdminPasswordChangeView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        current_password = request.data.get('current_password')
        new_password = request.data.get('new_password')
        
        if not request.user.check_password(current_password):
            return Response({"error": "Current password is incorrect"}, status=400)
            
        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user) # Keep user logged in
        
        AuditLog.objects.create(
            admin=request.user,
            target_user_email=request.user.email,
            action_type='PERMISSION_UPDATE',
            details="Admin changed their own password"
        )
        
        return Response({"msg": "Password updated successfully"})

class AdminAvatarUploadView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        if 'avatar' not in request.FILES:
            return Response({"error": "No image provided"}, status=400)
            
        avatar = request.FILES['avatar']
        request.user.avatar = avatar
        request.user.save()
        
        return Response({
            "msg": "Avatar uploaded successfully",
            "url": request.user.avatar.url
        })

class ArtworkListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        query = request.GET.get('q', '')
        status_filter = request.GET.get('status', '')
        hidden_filter = request.GET.get('hidden', '')
        sort = request.GET.get('sort', 'date_desc')
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 5))

        artworks = Artwork.objects.all()

        # Filtering
        if query:
            artworks = artworks.filter(Q(title__icontains=query) | Q(artist_name__icontains=query))
        
        if status_filter == 'sold':
            artworks = artworks.filter(is_sold=True)
        elif status_filter == 'available':
            artworks = artworks.filter(is_sold=False)

        if hidden_filter == 'true':
            artworks = artworks.filter(is_hidden=True)
        elif hidden_filter == 'false':
            artworks = artworks.filter(is_hidden=False)

        # Sorting
        if sort == 'price_asc':
            artworks = artworks.order_by('price')
        elif sort == 'price_desc':
            artworks = artworks.order_by('-price')
        else: # date_desc
            artworks = artworks.order_by('-created_at')

        # Pagination
        total = artworks.count()
        start = (page - 1) * limit
        end = start + limit
        paginated_artworks = artworks[start:end]

        serializer = ArtworkSerializer(paginated_artworks, many=True)
        return Response({
            "results": serializer.data,
            "total": total
        })

    def post(self, request):
        serializer = ArtworkSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ArtworkDetailView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, pk):
        try:
            artwork = Artwork.objects.get(pk=pk)
        except Artwork.DoesNotExist:
            return Response({"error": "Artwork not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = ArtworkSerializer(artwork, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            artwork = Artwork.objects.get(pk=pk)
            title = artwork.title
            artwork.delete()
            return Response({"msg": f"Artwork '{title}' deleted successfully"})
        except Artwork.DoesNotExist:
            return Response({"error": "Artwork not found"}, status=status.HTTP_404_NOT_FOUND)

class ArtworkStatusUpdateView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        try:
            artwork = Artwork.objects.get(pk=pk)
        except Artwork.DoesNotExist:
            return Response({"error": "Artwork not found"}, status=status.HTTP_404_NOT_FOUND)

        action = request.data.get('action')
        value = request.data.get('value')

        if action == 'sold':
            artwork.is_sold = str(value).lower() == 'true'
        elif action == 'hidden':
            artwork.is_hidden = str(value).lower() == 'true'
        else:
            return Response({"error": "Invalid action"}, status=status.HTTP_400_BAD_REQUEST)

        artwork.save()
        return Response({"msg": "Status updated successfully"})



# ✅ UI VIEWS

def home_view(request):
    if request.user.is_authenticated and (request.user.role == 'admin' or request.user.is_staff):
        return redirect('admin-dashboard')
        
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    
    artworks = Artwork.objects.filter(is_hidden=False).order_by('-created_at')
    
    if query:
        artworks = artworks.filter(Q(title__icontains=query) | Q(artist_name__icontains=query))
    if category:
        artworks = artworks.filter(category=category)
    if min_price:
        artworks = artworks.filter(price__gte=min_price)
    if max_price:
        artworks = artworks.filter(price__lte=max_price)
        
    categories = Artwork.CATEGORY_CHOICES
    
    context = {
        'artworks': artworks,
        'q': query,
        'selected_category': category,
        'min_price': min_price,
        'max_price': max_price,
        'categories': categories,
    }
    return render(request, 'home.html', context)

def artwork_detail_view(request, pk):
    try:
        artwork = Artwork.objects.get(pk=pk, is_hidden=False)
    except Artwork.DoesNotExist:
        return redirect('home')
    return render(request, 'artwork_detail.html', {'artwork': artwork})


def admin_dashboard_view(request):
    if not request.user.is_authenticated or not (request.user.role == 'admin' or request.user.is_staff):
        return redirect('login')
    return render(request, 'dashboard.html')


def signup_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if User.objects.filter(email=email).exists():
            return render(request, 'signup.html', {'error': 'Email already registered'})
            
        user = User.objects.create_user(email=email, username=username, password=password)
        user.is_active = False 
        user.save()

        uid = urlsafe_base64_encode(force_bytes(user.id))
        token = email_token.make_token(user)
        link = f"http://127.0.0.1:8000/verify/{uid}/{token}/"

        send_mail('Verify Email', f'Link: {link}', 'test@gmail.com', [user.email])
        return render(request, 'signup.html', {'success': 'Check terminal for verification link'})
    
    return render(request, 'signup.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        identifier = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        
        # Try finding user by email or username (case-insensitive)
        user = User.objects.filter(Q(email__iexact=identifier) | Q(username__iexact=identifier)).first()
        
        if user and user.check_password(password):
            if not user.is_verified:
                return render(request, 'login.html', {'error': 'Please verify your email first'})
            login(request, user)
            if user.role == 'admin' or user.is_staff:
                return redirect('admin-dashboard')
            return redirect('home')
        
        # Log failure for debugging in terminal if needed
        print(f"Login failed for identifier: {identifier}")
        return render(request, 'login.html', {'error': 'Invalid credentials. Please check your email/password and try again.'})
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


def verify_email_view(request, uid, token):
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(id=user_id)
        if email_token.check_token(user, token):
            user.is_verified = True
            user.is_active = True
            user.save()
            return render(request, 'verify_status.html', {'success': True})
        return render(request, 'verify_status.html', {'success': False, 'error': 'Invalid or expired token'})
    except Exception:
        return render(request, 'verify_status.html', {'success': False, 'error': 'Malformed verification link'})


def forgot_password_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        user = User.objects.filter(email=email).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.id))
            token = email_token.make_token(user)
            link = f"http://127.0.0.1:8000/reset-password/{uid}/{token}/"
            send_mail('Reset Password', f'Link: {link}', 'test@gmail.com', [user.email])
            return render(request, 'forgot_password.html', {'success': 'Check terminal for reset link'})
        return render(request, 'forgot_password.html', {'error': 'User with this email not found'})
    return render(request, 'forgot_password.html')


def reset_password_view(request, uid, token):
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(id=user_id)
        
        if not email_token.check_token(user, token):
            return render(request, 'verify_status.html', {'success': False, 'error': 'Invalid or expired reset token'})
            
        if request.method == 'POST':
            password = request.POST.get('password')
            confirm = request.POST.get('confirm_password')
            
            if password != confirm:
                return render(request, 'reset_password.html', {'error': 'Passwords do not match'})
                
            user.set_password(password)
            user.save()
            return render(request, 'verify_status.html', {'success': True, 'msg': 'Password updated! You can now login.'})
            
        return render(request, 'reset_password.html')
    except Exception:
        return render(request, 'verify_status.html', {'success': False, 'error': 'Invalid reset link'})