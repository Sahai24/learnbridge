from django.contrib import admin

from .models import Attempt, Book, Chapter, Classroom, Item, Learner, Override, Response, TeacherFeedback, Test

for m in (Classroom, Item, Learner, Response, Override, TeacherFeedback, Book, Chapter, Test, Attempt):
    admin.site.register(m)
