from django.contrib import admin
from .models import ItemReport


@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):

    list_display = (
        'item_id',
        'item_name',
        'item_report',
        'reporter',
        'resolution_status',
        'date_reported',
    )

    list_filter = (
        'item_report',
        'resolution_status',
        'item_type',
    )

    search_fields = (
        'item_name',
        'location',
        'reporter__username',
    )