from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('auth/login/', views.login),

    # Products
    path('products/', views.list_all_products),
    path('products/create/', views.create_product),

    # Defects - actions
    path('defects/submit/', views.submit_defect),
    path('defects/<int:defect_id>/accept/', views.accept_defect),
    path('defects/<int:defect_id>/reject/', views.reject_defect),
    path('defects/<int:defect_id>/duplicate/', views.duplicate_defect),
    path('defects/<int:defect_id>/assign/', views.assign_defect),
    path('defects/<int:defect_id>/fix/', views.fix_defect),
    path('defects/<int:defect_id>/resolve/', views.resolve_defect),
    path('defects/<int:defect_id>/cannot-reproduce/', views.cannot_reproduce_defect),
    path('defects/<int:defect_id>/reopen/', views.reopen_defect),
    path('defects/<int:defect_id>/comments/', views.comments),

    # Defects - listing
    path('defects/', views.list_all_defects),
    path('defects/<str:status_filter>/', views.list_defects_by_status),

    # Developer effectiveness
    path('developers/<str:developer_id>/effectiveness/', views.DeveloperEffectivenessView.as_view()),
]
