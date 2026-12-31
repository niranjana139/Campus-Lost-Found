from django.urls import path
from . import views

urlpatterns = [
    path(
        'dashboard/',
        views.item_dashboard,
        name='item_dashboard'
    ),
    path('my-reports/', views.my_reports, name='my_reports'),
    path(
        'update-profile/',
        views.update_profile,
        name='update_profile'
    ),
    path('logout/',views.logout,name='logout'), 
    path(
    'search/',
    views.search_items,
    name='search_items'
),
  path(
        'claim/<int:item_id>/',
        views.claim_item,
        name='claim_item'
    ),
   
]