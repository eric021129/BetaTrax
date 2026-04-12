from rest_framework import serializers
from .models import Defect, Product, Comment

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['product_id', 'name', 'version']


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'author_id', 'text', 'created_at']
        read_only_fields = ['id', 'created_at']


class SubmitDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'title', 'description', 'steps', 'tester_email', 'created_at']
        read_only_fields = ['id']


class PODefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_email', 'assigned_to', 'created_at']
        read_only_fields = ['id', 'product_id', 'status', 'version', 'title', 'description', 'steps', 'tester_email', 'assigned_to', 'created_at']


class POListDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_email', 'assigned_to', 'created_at']
        read_only_fields = fields


class DeveloperDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_email', 'assigned_to', 'created_at']
        read_only_fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_email', 'assigned_to', 'created_at']

