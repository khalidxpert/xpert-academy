from django.urls import path
from . import views

urlpatterns = [
    path('courses/', views.course_list, name='academy-course-list'),
    path('courses/categories/', views.course_categories, name='academy-categories'),
    path('courses/mine/', views.my_courses, name='academy-my-courses'),
    path('courses/create/', views.course_create, name='academy-course-create'),
    path('courses/<int:course_id>/delete/', views.course_delete, name='academy-course-delete'),
    path('courses/<int:course_id>/upload-image/', views.course_upload_image, name='academy-course-upload-image'),
    path('courses/<int:course_id>/boost/approve/', views.course_boost_approve, name='academy-boost-approve'),
    path('courses/<int:course_id>/boost/complete/', views.course_boost_complete, name='academy-boost-complete'),
    path('courses/<int:course_id>/lessons/create/', views.lesson_create, name='academy-lesson-create'),
    path('courses/<int:course_id>/enroll/', views.enroll_create, name='academy-enroll-create'),

    path('lessons/<int:lesson_id>/delete/', views.lesson_delete, name='academy-lesson-delete'),
    path('lessons/<int:lesson_id>/complete/', views.lesson_mark_complete, name='academy-lesson-complete'),

    path('enrollments/<int:enrollment_id>/approve/', views.enroll_approve_payment, name='academy-enroll-approve'),
    path('enrollments/<int:enrollment_id>/complete/', views.enroll_complete_payment, name='academy-enroll-complete'),
    path('enrollments/<int:enrollment_id>/review/', views.course_review_create, name='academy-review-create'),
    path('enrollments/mine/', views.my_enrollments, name='academy-my-enrollments'),

    path('wallet/balance/', views.wallet_balance, name='academy-wallet-balance'),
    path('wallet/ledger/', views.wallet_ledger, name='academy-wallet-ledger'),
    path('wallet/withdraw/', views.wallet_withdraw, name='academy-wallet-withdraw'),
    path('wallet/withdrawals/', views.wallet_withdrawals, name='academy-wallet-withdrawals'),
    path('admin/revenue-summary/', views.admin_revenue_summary, name='academy-admin-revenue'),

    # Keep last - course detail by slug
    path('courses/<slug:slug>/', views.course_detail, name='academy-course-detail'),
]
