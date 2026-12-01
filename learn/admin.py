from django.contrib import admin

from .models import Attempt, Book, Chapter, Classroom, Item, Learner, Override, Response, TeacherFeedback, Test


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    exclude = ("pin_hash",)


for m in (Classroom, Item, Response, Override, TeacherFeedback, Book, Chapter, Test, Attempt):
    admin.site.register(m)

