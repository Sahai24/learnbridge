from django.urls import path, re_path

from . import booktests, dashboards, tts, views

urlpatterns = [
    path("api/session/", views.session),
    path("api/tts/", tts.tts),
    # learner
    path("api/learner/start/", views.learner_start),
    path("api/learner/leave/", views.learner_leave),
    path("api/learner/activity/", views.learner_activity),
    path("api/learner/answer/", views.learner_answer),
    path("api/learner/summary/", views.learner_summary),
    path("api/learner/summary/continue/", views.learner_summary_continue),
    path("api/learner/subject/", views.learner_subject),
    path("api/learner/dashboard/", dashboards.learner_dashboard),
    path("api/learner/join/", dashboards.learner_join),
    path("api/learner/self/", dashboards.learner_self),
    path("api/learner/self/exit/", dashboards.learner_self_exit),
    # accounts
    path("api/auth/login/", views.auth_login),
    path("api/auth/logout/", views.auth_logout),
    path("api/auth/register/", views.auth_register),
    path("api/auth/dev/", views.auth_dev),
    path("api/auth/dev/accounts/", views.auth_dev_accounts),
    # teacher
    path("api/teacher/overview/", dashboards.teacher_overview),
    path("api/teacher/classes/", views.teacher_classes),
    path("api/teacher/classes/<str:code>/", views.teacher_class),
    path("api/teacher/classes/<str:code>/learners/<int:pk>/", views.teacher_learner),
    # ebooks, tests and student reports
    path("api/teacher/tests/", booktests.teacher_all_tests),
    path("api/teacher/classes/<str:code>/books/", booktests.class_books),
    path("api/teacher/classes/<str:code>/books/<int:pk>/delete/", booktests.book_delete),
    path("api/teacher/classes/<str:code>/chapters/<int:pk>/", booktests.chapter_detail),
    path("api/teacher/classes/<str:code>/chapters/<int:pk>/generate/", booktests.chapter_generate),
    path("api/teacher/classes/<str:code>/questions/<str:key>/", booktests.question_review),
    path("api/teacher/classes/<str:code>/tests/", booktests.class_tests),
    path("api/teacher/classes/<str:code>/tests/<int:pk>/", booktests.teacher_test),
    path("api/teacher/classes/<str:code>/learners/<int:pk>/report/", booktests.learner_report),
    path("api/learner/tests/", booktests.learner_tests),
    path("api/learner/self-tests/", booktests.learner_self_test_create),
    path("api/learner/tests/<int:pk>/start/", booktests.learner_test_start),
    path("api/learner/attempts/<int:pk>/", booktests.learner_attempt),
    path("api/learner/attempts/<int:pk>/submit/", booktests.learner_attempt_submit),
    # super admin
    path("api/admin/overview/", dashboards.admin_overview),
    path("api/admin/users/", dashboards.admin_users),
    path("api/admin/users/<int:pk>/", dashboards.admin_user_toggle),
    path("api/admin/items/", dashboards.admin_items),
    path("api/admin/learners/", dashboards.admin_learners),
    path("api/admin/learners/<int:pk>/delete/", dashboards.admin_learner_delete),
    path("api/admin/feedback/", dashboards.admin_feedback),
    path("api/admin/export/", dashboards.admin_export),
    path("api/feedback/", views.feedback),
    path("api/research/", views.research),
    re_path(r"^(?!api/|admin/|assets/)(?P<path>.*)$", views.spa),
]
