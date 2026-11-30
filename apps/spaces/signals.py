from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.academics.models import Course

from .services import add_level_students, ensure_course_space


@receiver(post_save, sender=Course)
def create_course_space(sender, instance, created, **kwargs):
    if created:
        space = ensure_course_space(instance)
        add_level_students(space)
