from django.contrib import admin

from .models import Classroom, Item, Learner, Override, Response, TeacherFeedback

for m in (Classroom, Item, Learner, Response, Override, TeacherFeedback):
    admin.site.register(m)
