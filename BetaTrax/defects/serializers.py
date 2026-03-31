from rest_framework import serializers
from .models import Defect, Product

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['product_id', 'owner', 'developer']

class SubmitDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'title', 'description', 'steps', 'tester_id', 'tester_email', 'created_at']
        read_only_fields = ['id']


class PODefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_id', 'tester_email', 'assigned_to', 'created_at']
        read_only_fields = ['id', 'product_id', 'status', 'version', 'title', 'description', 'steps', 'tester_id', 'tester_email', 'assigned_to', 'created_at']


class DeveloperDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_id', 'tester_email', 'assigned_to', 'created_at']
        read_only_fields = ['id', 'product_id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'tester_id', 'tester_email', 'created_at']