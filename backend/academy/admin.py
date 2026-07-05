from django.contrib import admin
from django.utils import timezone
from .models import InstructorProfile, Course, Lesson, Enrollment, LessonProgress, CourseReview, AcademyWithdrawal


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'created_at')
    search_fields = ('user__username', 'title')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'category', 'price_pi', 'students_count', 'is_active', 'is_boosted')
    list_filter = ('category', 'level', 'is_active', 'is_boosted')
    search_fields = ('title', 'instructor__username')
    inlines = [LessonInline]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('course', 'student', 'price_pi', 'status', 'enrolled_at')
    list_filter = ('status',)
    search_fields = ('course__title', 'student__username')


@admin.register(CourseReview)
class CourseReviewAdmin(admin.ModelAdmin):
    list_display = ('course', 'student', 'rating', 'created_at')
    list_filter = ('rating',)


@admin.register(AcademyWithdrawal)
class AcademyWithdrawalAdmin(admin.ModelAdmin):
    list_display = ('id', 'instructor', 'amount', 'pi_wallet_address', 'status', 'tx_id', 'requested_at', 'processed_at')
    list_filter = ('status',)
    search_fields = ('instructor__username', 'pi_wallet_address', 'tx_id')
    actions = ['mark_approved', 'mark_rejected']

    def mark_approved(self, request, queryset):
        updated = queryset.exclude(tx_id='').exclude(tx_id__isnull=True).update(status='approved', processed_at=timezone.now())
        skipped = queryset.count() - updated
        if skipped:
            self.message_user(request, f'{updated} approved. {skipped} skipped - enter a tx_id first.')
        else:
            self.message_user(request, f'{updated} withdrawal(s) approved.')
    mark_approved.short_description = 'Mark as approved (requires tx_id already entered)'

    def mark_rejected(self, request, queryset):
        updated = queryset.update(status='rejected', processed_at=timezone.now())
        self.message_user(request, f'{updated} withdrawal(s) rejected.')
    mark_rejected.short_description = 'Mark as rejected'
