from django.apps import AppConfig

class InternsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'interns'

    def ready(self):
        import interns.signals  # register signal handlers if any
