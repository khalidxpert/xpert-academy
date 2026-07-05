import os
import requests
from datetime import timedelta
from django.db.models import Sum, Count
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import InstructorProfile, Course, Lesson, Enrollment, LessonProgress, CourseReview, AcademyWithdrawal

PI_API_KEY = os.getenv('PI_API_KEY', '')
PI_API_URL = 'https://api.minepi.com/v2'
PLATFORM_COMMISSION_PERCENT = 5


# ==================== COURSES ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def course_categories(request):
    cats = (
        Course.objects.filter(is_active=True)
        .values('category')
        .annotate(count=Count('id'))
        .order_by('-count')
    )
    return Response({'categories': [{'name': c['category'], 'count': c['count']} for c in cats]})


@api_view(['GET'])
@permission_classes([AllowAny])
def course_list(request):
    category = request.GET.get('category', '')
    search = request.GET.get('search', '')

    courses = Course.objects.filter(is_active=True).select_related('instructor')
    if category:
        courses = courses.filter(category=category)
    if search:
        courses = courses.filter(title__icontains=search)

    courses = list(courses)

    interest_keywords = []
    if request.user.is_authenticated:
        try:
            from core.models import UserProfile
            profile = UserProfile.objects.filter(user=request.user).first()
            if profile and profile.interests:
                interest_keywords = [w.strip().lower() for w in profile.interests.split(',') if w.strip()]
        except Exception:
            interest_keywords = []

    def relevance(c):
        if not interest_keywords:
            return 0
        haystack = f'{c.category} {c.title} {c.description}'.lower()
        return sum(1 for kw in interest_keywords if kw in haystack)

    courses.sort(key=lambda c: (not c.is_boosted, -relevance(c), -c.created_at.timestamp()))

    data = []
    for c in courses:
        avg_rating = 0
        reviews = CourseReview.objects.filter(course=c)
        if reviews:
            avg_rating = round(sum(r.rating for r in reviews) / reviews.count(), 1)
        data.append({
            'id': c.id, 'slug': c.slug, 'title': c.title, 'category': c.category, 'level': c.level,
            'cover_image': c.cover_image.url if c.cover_image else None,
            'price_pi': c.price_pi, 'is_boosted': c.is_boosted,
            'instructor_username': c.instructor.username,
            'students_count': c.students_count, 'lessons_count': c.lessons.count(),
            'avg_rating': avg_rating, 'total_reviews': reviews.count(),
            'matched_interest': relevance(c) > 0,
        })
    return Response({'courses': data, 'personalized': bool(interest_keywords)})


@api_view(['GET'])
@permission_classes([AllowAny])
def course_detail(request, slug):
    try:
        c = Course.objects.select_related('instructor').get(slug=slug, is_active=True)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    c.views_count += 1
    c.save(update_fields=['views_count'])

    try:
        ip = c.instructor.academy_instructor_profile
        instructor_title = ip.title
        instructor_bio = ip.bio
    except InstructorProfile.DoesNotExist:
        instructor_title = ''
        instructor_bio = ''

    lessons = c.lessons.all().order_by('order')
    reviews = CourseReview.objects.filter(course=c).order_by('-created_at')
    avg_rating = round(sum(r.rating for r in reviews) / reviews.count(), 1) if reviews else 0

    is_enrolled = False
    progress_percent = 0
    if request.user.is_authenticated:
        enrollment = Enrollment.objects.filter(student=request.user, course=c, status='active').first()
        if enrollment:
            is_enrolled = True
            progress_percent = enrollment.progress_percent()

    return Response({
        'id': c.id, 'slug': c.slug, 'title': c.title, 'category': c.category, 'level': c.level,
        'description': c.description, 'cover_image': c.cover_image.url if c.cover_image else None,
        'price_pi': c.price_pi, 'is_boosted': c.is_boosted,
        'instructor_username': c.instructor.username, 'instructor_title': instructor_title, 'instructor_bio': instructor_bio,
        'students_count': c.students_count, 'avg_rating': avg_rating, 'total_reviews': reviews.count(),
        'is_enrolled': is_enrolled, 'progress_percent': progress_percent,
        'lessons': [{
            'id': l.id, 'title': l.title, 'duration_minutes': l.duration_minutes,
            'is_preview': l.is_preview,
            'video_url': l.video_url if (l.is_preview or is_enrolled) else None,
            'content': l.content if (l.is_preview or is_enrolled) else '',
        } for l in lessons],
        'reviews': [{
            'reviewer': r.student.username, 'rating': r.rating, 'comment': r.comment, 'created_at': r.created_at,
        } for r in reviews[:20]],
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_courses(request):
    courses = Course.objects.filter(instructor=request.user).order_by('-created_at')
    data = [{
        'id': c.id, 'slug': c.slug, 'title': c.title, 'price_pi': c.price_pi,
        'is_active': c.is_active, 'is_boosted': c.is_boosted,
        'cover_image': c.cover_image.url if c.cover_image else None,
        'students_count': c.students_count, 'lessons_count': c.lessons.count(),
    } for c in courses]
    return Response({'courses': data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def course_create(request):
    data = request.data
    course = Course.objects.create(
        instructor=request.user,
        title=data.get('title', ''),
        category=data.get('category', 'other'),
        level=data.get('level', 'beginner'),
        description=data.get('description', ''),
        price_pi=data.get('price_pi', 0),
    )
    return Response({'success': True, 'id': course.id, 'slug': course.slug})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def course_upload_image(request, course_id):
    try:
        course = Course.objects.get(id=course_id, instructor=request.user)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    image = request.FILES.get('image')
    if not image:
        return Response({'error': 'image is required'}, status=400)
    course.cover_image = image
    course.save()
    return Response({'success': True, 'cover_image': course.cover_image.url})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def course_delete(request, course_id):
    try:
        course = Course.objects.get(id=course_id, instructor=request.user)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)
    course.delete()
    return Response({'success': True})


# ==================== LESSONS ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def lesson_create(request, course_id):
    try:
        course = Course.objects.get(id=course_id, instructor=request.user)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    data = request.data
    order = course.lessons.count()
    lesson = Lesson.objects.create(
        course=course,
        title=data.get('title', ''),
        video_url=data.get('video_url', ''),
        content=data.get('content', ''),
        duration_minutes=data.get('duration_minutes', 10),
        order=order,
        is_preview=data.get('is_preview', False),
    )
    return Response({'success': True, 'id': lesson.id})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def lesson_delete(request, lesson_id):
    try:
        lesson = Lesson.objects.get(id=lesson_id, course__instructor=request.user)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=404)
    lesson.delete()
    return Response({'success': True})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def lesson_mark_complete(request, lesson_id):
    try:
        lesson = Lesson.objects.get(id=lesson_id)
        enrollment = Enrollment.objects.get(student=request.user, course=lesson.course, status='active')
    except (Lesson.DoesNotExist, Enrollment.DoesNotExist):
        return Response({'error': 'Not enrolled or lesson not found'}, status=404)

    progress, _ = LessonProgress.objects.update_or_create(
        enrollment=enrollment, lesson=lesson,
        defaults={'completed': True, 'completed_at': timezone.now()},
    )

    percent = enrollment.progress_percent()
    if percent == 100 and not enrollment.completed_at:
        enrollment.completed_at = timezone.now()
        enrollment.save(update_fields=['completed_at'])

    return Response({'success': True, 'progress_percent': percent})


# ==================== COURSE BOOST ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def course_boost_approve(request, course_id):
    try:
        Course.objects.get(id=course_id, instructor=request.user)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    payment_id = request.data.get('payment_id')
    if not payment_id:
        return Response({'error': 'payment_id required'}, status=400)

    try:
        resp = requests.post(
            f'{PI_API_URL}/payments/{payment_id}/approve',
            headers={'Authorization': f'Key {PI_API_KEY}'},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return Response({'error': 'Pi approval failed', 'detail': str(e)}, status=400)

    return Response({'status': 'approved'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def course_boost_complete(request, course_id):
    try:
        course = Course.objects.get(id=course_id, instructor=request.user)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    payment_id = request.data.get('payment_id')
    txid = request.data.get('txid')
    amount = request.data.get('amount', 0)
    days = int(request.data.get('days', 7))
    if not payment_id or not txid:
        return Response({'error': 'payment_id and txid required'}, status=400)

    try:
        resp = requests.post(
            f'{PI_API_URL}/payments/{payment_id}/complete',
            headers={'Authorization': f'Key {PI_API_KEY}'},
            json={'txid': txid},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return Response({'error': 'Pi completion failed', 'detail': str(e)}, status=400)

    course.is_boosted = True
    course.boost_expires = timezone.now() + timedelta(days=days)
    course.boost_pi_paid = amount
    course.save()

    return Response({'status': 'boosted', 'boost_expires': course.boost_expires})


# ==================== ENROLLMENT ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enroll_create(request, course_id):
    try:
        course = Course.objects.get(id=course_id, is_active=True)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found'}, status=404)

    if course.instructor_id == request.user.id:
        return Response({'error': "You can't enroll in your own course"}, status=400)

    if Enrollment.objects.filter(student=request.user, course=course).exclude(status='cancelled').exists():
        return Response({'error': 'You are already enrolled in this course'}, status=400)

    if course.price_pi and course.price_pi > 0:
        enrollment = Enrollment.objects.create(student=request.user, course=course, status='pending', price_pi=course.price_pi)
        return Response({'success': True, 'enrollment_id': enrollment.id, 'requires_payment': True, 'price_pi': course.price_pi})
    else:
        enrollment = Enrollment.objects.create(student=request.user, course=course, status='active', price_pi=0, paid_at=timezone.now())
        course.students_count += 1
        course.save(update_fields=['students_count'])
        return Response({'success': True, 'enrollment_id': enrollment.id, 'requires_payment': False})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enroll_approve_payment(request, enrollment_id):
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id, student=request.user)
    except Enrollment.DoesNotExist:
        return Response({'error': 'Enrollment not found'}, status=404)

    payment_id = request.data.get('payment_id')
    if not payment_id:
        return Response({'error': 'payment_id required'}, status=400)

    try:
        resp = requests.post(
            f'{PI_API_URL}/payments/{payment_id}/approve',
            headers={'Authorization': f'Key {PI_API_KEY}'},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return Response({'error': 'Pi approval failed', 'detail': str(e)}, status=400)

    enrollment.payment_id = payment_id
    enrollment.save()
    return Response({'status': 'approved'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enroll_complete_payment(request, enrollment_id):
    try:
        enrollment = Enrollment.objects.select_related('course').get(id=enrollment_id, student=request.user)
    except Enrollment.DoesNotExist:
        return Response({'error': 'Enrollment not found'}, status=404)

    payment_id = request.data.get('payment_id')
    txid = request.data.get('txid')
    if not payment_id or not txid:
        return Response({'error': 'payment_id and txid required'}, status=400)

    try:
        resp = requests.post(
            f'{PI_API_URL}/payments/{payment_id}/complete',
            headers={'Authorization': f'Key {PI_API_KEY}'},
            json={'txid': txid},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return Response({'error': 'Pi completion failed', 'detail': str(e)}, status=400)

    enrollment.txid = txid
    enrollment.status = 'active'
    enrollment.paid_at = timezone.now()
    enrollment.platform_commission_pi = round(enrollment.price_pi * (PLATFORM_COMMISSION_PERCENT / 100), 6)
    enrollment.save()

    enrollment.course.students_count += 1
    enrollment.course.save(update_fields=['students_count'])

    return Response({'status': 'active'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_enrollments(request):
    enrollments = Enrollment.objects.filter(student=request.user, status='active').select_related('course').order_by('-enrolled_at')
    data = [{
        'id': e.id, 'course_id': e.course.id, 'course_title': e.course.title, 'course_slug': e.course.slug,
        'progress_percent': e.progress_percent(), 'completed_at': e.completed_at,
    } for e in enrollments]
    return Response({'enrollments': data})


# ==================== REVIEWS ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def course_review_create(request, enrollment_id):
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id, student=request.user, status='active')
    except Enrollment.DoesNotExist:
        return Response({'error': 'Enrollment not found'}, status=404)

    if hasattr(enrollment, 'review'):
        return Response({'error': 'You already reviewed this course'}, status=400)

    rating = int(request.data.get('rating', 5))
    comment = request.data.get('comment', '')

    CourseReview.objects.create(enrollment=enrollment, student=request.user, course=enrollment.course, rating=rating, comment=comment)
    return Response({'success': True})


# ==================== WALLET ====================

def _instructor_balance(user):
    completed = Enrollment.objects.filter(course__instructor=user, status='active', price_pi__gt=0)
    net_total = sum((e.price_pi - e.platform_commission_pi) for e in completed)
    reserved = AcademyWithdrawal.objects.filter(instructor=user, status__in=['pending', 'approved']).aggregate(total=Sum('amount'))['total'] or 0
    return round(net_total - reserved, 6)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wallet_balance(request):
    completed = Enrollment.objects.filter(course__instructor=request.user, status='active', price_pi__gt=0)
    total_earned = sum((e.price_pi - e.platform_commission_pi) for e in completed)
    return Response({
        'available_balance_pi': _instructor_balance(request.user),
        'total_earned_pi': round(total_earned, 6),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wallet_ledger(request):
    enrollments = Enrollment.objects.filter(course__instructor=request.user, status='active', price_pi__gt=0).select_related('course', 'student').order_by('-paid_at')
    entries = [{
        'enrollment_id': e.id, 'course_title': e.course.title, 'student': e.student.username,
        'gross_pi': e.price_pi, 'commission_pi': e.platform_commission_pi,
        'net_pi': round(e.price_pi - e.platform_commission_pi, 6), 'date': e.paid_at,
    } for e in enrollments]
    return Response({'entries': entries})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def wallet_withdraw(request):
    try:
        amount = float(request.data.get('amount', 0))
    except (TypeError, ValueError):
        return Response({'error': 'Invalid amount'}, status=400)

    wallet_address = request.data.get('pi_wallet_address', '').strip()
    if not wallet_address:
        return Response({'error': 'pi_wallet_address is required'}, status=400)

    balance = _instructor_balance(request.user)
    if amount <= 0 or amount > balance:
        return Response({'error': f'Amount exceeds your available balance of {balance} Pi.'}, status=400)

    withdrawal = AcademyWithdrawal.objects.create(
        instructor=request.user, amount=amount, pi_wallet_address=wallet_address, status='pending',
    )
    return Response({'success': True, 'id': withdrawal.id})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wallet_withdrawals(request):
    withdrawals = AcademyWithdrawal.objects.filter(instructor=request.user).order_by('-requested_at')
    data = [{
        'id': w.id, 'amount': w.amount, 'status': w.status, 'tx_id': w.tx_id, 'requested_at': w.requested_at,
    } for w in withdrawals]
    return Response({'withdrawals': data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_revenue_summary(request):
    if not request.user.is_staff:
        return Response({'error': 'Forbidden'}, status=403)

    commission_total = Enrollment.objects.filter(status='active').aggregate(total=Sum('platform_commission_pi'))['total'] or 0
    pending_withdrawals = AcademyWithdrawal.objects.filter(status='pending').aggregate(total=Sum('amount'))['total'] or 0
    paid_withdrawals = AcademyWithdrawal.objects.filter(status='approved').aggregate(total=Sum('amount'))['total'] or 0

    return Response({
        'platform_commission_pi': round(commission_total, 6),
        'pending_withdrawals_pi': round(pending_withdrawals, 6),
        'paid_out_pi': round(paid_withdrawals, 6),
    })
