from rest_framework import serializers
from .models import User, AuditLog, Artwork

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email', 'username', 'password']

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        user.is_active = False
        user.save()
        return user

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'role', 'is_active', 'is_verified', 'date_joined']

class AuditLogSerializer(serializers.ModelSerializer):
    admin_email = serializers.EmailField(source='admin.email', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = ['id', 'admin_email', 'target_user_email', 'action_type', 'details', 'timestamp']

class ArtworkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artwork
        fields = ['id', 'title', 'description', 'price', 'category', 'artist_name', 'image', 'is_sold', 'is_hidden', 'created_at']