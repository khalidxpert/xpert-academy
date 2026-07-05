from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify


class InstructorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='academy_instructor_profile')
    title = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    pi_wallet_address = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} - {self.title or "Instructor"}'


class Course(models.Model):
    CATEGORY_CHOICES = [
        ('development', 'Development'), ('business', 'Business'), ('design', 'Design'),
        ('marketing', 'Marketing'), ('it_software', 'IT & Software'), ('personal_dev', 'Personal Development'),
        ('language', 'Language'), ('music', 'Music'), ('other', 'Other'),
    ]
    LEVEL_CHOICES = [('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')]

    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='academy_courses')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES, default='other')
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES, default='beginner')
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='academy/courses/', blank=True, null=True)

    price_pi = models.FloatField(default=0)  # 0 = free course

    is_active = models.BooleanField(default=True)
    is_boosted = models.BooleanField(default=False)
    boost_expires = models.DateTimeField(null=True, blank=True)
    boost_pi_paid = models.FloatField(default=0)

    students_count = models.IntegerField(default=0)
    views_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:200]
            slug = base_slug
            counter = 1
            while Course.objects.filter(slug=slug).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    video_url = models.URLField(blank=True, help_text="External video link (e.g. hosted on XpertTube or elsewhere)")
    content = models.TextField(blank=True, help_text="Text content / notes for this lesson")
    duration_minutes = models.PositiveIntegerField(default=10)
    order = models.PositiveSmallIntegerField(default=0)
    is_preview = models.BooleanField(default=False, help_text="Free preview - viewable without enrolling")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.course.title} - {self.title}'


class Enrollment(models.Model):
    STATUS_CHOICES = [('pending', 'Pending Payment'), ('active', 'Active'), ('cancelled', 'Cancelled')]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='academy_enrollments')
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='enrollments')

    price_pi = models.FloatField(default=0)
    platform_commission_pi = models.FloatField(default=0)
    payment_id = models.CharField(max_length=200, blank=True)
    txid = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    enrolled_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'course')

    def progress_percent(self):
        total = self.course.lessons.count()
        if total == 0:
            return 0
        done = LessonProgress.objects.filter(enrollment=self, completed=True).count()
        return round((done / total) * 100)

    def __str__(self):
        return f'{self.student.username} -> {self.course.title} ({self.status})'


class LessonProgress(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name='lesson_progress')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='progress_entries')
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('enrollment', 'lesson')


class CourseReview(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name='review')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.student.username} -> {self.course.title} ({self.rating}★)'


class AcademyWithdrawal(models.Model):
    STATUS_CHOICES = [('pending', 'Pending review'), ('approved', 'Approved and paid'), ('rejected', 'Rejected')]

    instructor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='academy_withdrawals')
    amount = models.FloatField()
    pi_wallet_address = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    tx_id = models.CharField(max_length=200, blank=True, null=True)

    requested_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.instructor.username} - {self.amount} Pi ({self.status})'
