from django.urls import path
from . import views

urlpatterns = [
    # Products
    path('products/all/', views.list_all_products),

    # Defects - admin view
    path('defects/all/', views.list_all_defects),             # GET  - all defects

    # Defects - product-specific views
    path('<str:user_id>/defects', views.list_user_defects),         # GET  - PO or dev defects

    # Defect actions
    path('defects/submit/', views.submit_defect),
    path('<str:po_id>/defects/accept/<int:defect_id>', views.accept_defect),
    path('<str:po_id>/defects/reject/<int:defect_id>', views.reject_defect),
    path('<str:po_id>/defects/duplicate/<int:defect_id>', views.duplicate_defect),
    path('<str:dev_id>/defects/assign/<int:defect_id>', views.assign_defect),
    path('<str:dev_id>/defects/fix/<int:defect_id>', views.fix_defect),
    path('<str:po_id>/defects/resolve/<int:defect_id>', views.resolve_defect),

    # PBI-13: Product registration
    path('<str:po_id>/products/create/', views.create_product),
    path('<str:po_id>/products/<str:product_id>/assign-developer/', views.assign_developer_to_product),

    # PBI-11: Comments
    path('<str:user_id>/defects/<int:defect_id>/comments/', views.add_comment),
    path('defects/<int:defect_id>/comments/', views.list_comments),
]