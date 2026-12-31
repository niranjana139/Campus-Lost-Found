
from django.contrib import admin

from .models import  ItemMatch,ItemClaim


@admin.register(ItemClaim)
class ItemClaimAdmin(admin.ModelAdmin):

    list_display = (
        'claim_id',
        'get_claimant',
        'get_account_type',
        'get_lost_item',
        'get_found_item',
        'claim_status',
        'claimed_at',
        'reviewed_at',
    )

    list_filter = (
        'claim_status',
        'claimed_at',
    )

    search_fields = (
        'student__username',
        'student__email',
        'staff__username',
        'staff__email',
        'lost_item__item_name',
        'found_item__item_name',
    )

    readonly_fields = (
        'claim_id',
        'get_claimant',
        'get_account_type',
        'student',
        'staff',
        'lost_item',
        'found_item',
        'claimed_at',
        'reviewed_at',
    )

    fieldsets = (

        ('Claimant Details', {
            'fields': (
                'get_claimant',
                'get_account_type',
                'student',
                'staff',
            )
        }),

        ('Item Details', {
            'fields': (
                'lost_item',
                'found_item',
            )
        }),

        ('Claim Review', {
            'fields': (
                'claim_status',
                'claimed_at',
                'reviewed_at',
            )
        }),

    )

    # -----------------------------------------
    # DISPLAY CLAIMANT
    # -----------------------------------------

    @admin.display(description='Claimant')
    def get_claimant(self, obj):

        if obj.student:
            return obj.student.username

        if obj.staff:
            return obj.staff.username

        return 'Unknown'

    # -----------------------------------------
    # DISPLAY ACCOUNT TYPE
    # -----------------------------------------

    @admin.display(description='Account Type')
    def get_account_type(self, obj):

        if obj.student:
            return 'Student'

        if obj.staff:
            return 'Staff'

        return 'Unknown'

    # -----------------------------------------
    # DISPLAY LOST ITEM
    # -----------------------------------------

    @admin.display(description='Lost Item')
    def get_lost_item(self, obj):

        return obj.lost_item.item_name

    # -----------------------------------------
    # DISPLAY FOUND ITEM
    # -----------------------------------------

    @admin.display(description='Found Item')
    def get_found_item(self, obj):

        return obj.found_item.item_name

    # -----------------------------------------
    # QUERYSET OPTIMIZATION
    # -----------------------------------------

    def get_queryset(self, request):

        return super().get_queryset(request).select_related(
            'student',
            'staff',
            'lost_item',
            'found_item',
        )


# -----------------------------------------
# EXISTING ITEMMATCH ADMIN
# -----------------------------------------

@admin.register(ItemMatch)
class ItemMatchAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'lost_item',
        'found_item',
        'match_status',
    )

    list_filter = (
        'match_status',
    )
