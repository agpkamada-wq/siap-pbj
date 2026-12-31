
from django.utils import timezone
from front_lawang.user.models import GoSession

class GoSessionCleanupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # bersihkan 100 sesi expired secara random, biar tidak berat
        try:
            GoSession.objects.filter(expire_date__lt=timezone.now()).delete()
        except:
            pass
        return self.get_response(request)
