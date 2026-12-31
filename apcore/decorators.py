from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import get_user_model
import json

# FIX IMPORT - coba 2 lokasi yang umum
try:
    # Kalau models kamu di front_lawang/models.py (sesuai file fix kemarin)
    from front_lawang.user.models import GoSession, GoUserGroups, GoUser
except ImportError:
    try:
        # Kalau models kamu di front_lawang/user/models.py
        from front_lawang.user.models import GoSession, GoUserGroups, GoUser
    except ImportError:
        # Fallback kalau GoSession sudah dihapus (pakai Opsi B full)
        from front_lawang.user.models import GoUserGroups, GoUser
        GoSession = None


def custom_session_required(view_func):
    """
    Hybrid decorator:
    1. Cek dulu login bawaan Django (request.user.is_authenticated) - Opsi B
    2. Kalau belum, cek cookie go_session_id lama - Opsi A (untuk backward compat)
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # --- OPSI B: Session Django bawaan (REKOMENDASI) ---
        if request.user.is_authenticated:
            # Set atribut biar kompatibel sama kode lama
            request.go_user = request.user
            request.go_permissions = request.session.get('user_permissions', [])
            request.go_groups = request.session.get('user_groups', [])
            return view_func(request, *args, **kwargs)

        # --- OPSI A: Fallback ke go_session manual (kode lama kamu) ---
        # Ini biar gak langsung error kalau ada user yang masih pakai cookie lama
        if GoSession is not None:
            session_key = request.COOKIES.get('go_session_id')
            if session_key:
                try:
                    sesi = GoSession.objects.select_related('go_user').get(session_key=session_key)
                    if sesi.expire_date < timezone.now():
                        sesi.delete()
                        messages.error(request, "Sesi telah berakhir.")
                        resp = redirect("lawang")
                        resp.delete_cookie('go_session_id')
                        return resp
                    
                    if not sesi.go_user.is_active:
                        sesi.delete()
                        messages.error(request, "Akun tidak aktif.")
                        resp = redirect("lawang")
                        resp.delete_cookie('go_session_id')
                        return resp
                        
                    request.go_user = sesi.go_user
                    try:
                        request.go_permissions = json.loads(sesi.session_data) if sesi.session_data else []
                    except json.JSONDecodeError:
                        request.go_permissions = []
                    request.go_session = sesi
                    # Tetap izinkan akses walau pakai session lama
                    return view_func(request, *args, **kwargs)
                    
                except GoSession.DoesNotExist:
                    pass  # lanjut ke error di bawah

        # Jika dua-duanya gagal
        messages.error(request, "Silakan login terlebih dahulu.")
        return redirect("lawang")
            
    return _wrapped_view


def role_required(allowed_roles):
    """
    Cek apakah user punya salah satu role di allowed_roles
    Contoh: @role_required(['Admin', 'Supervisor'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            # Ambil go_user dari decorator sebelumnya atau dari request.user
            go_user = getattr(request, 'go_user', None) or getattr(request, 'user', None)
            
            if not go_user or not getattr(go_user, 'is_authenticated', False):
                # kalau pakai go_user custom yang bukan dari Django auth, cek is_active
                if not go_user:
                    messages.error(request, "Sesi tidak valid.")
                    return redirect("lawang")
            
            # Superuser selalu boleh
            if getattr(go_user, 'is_superuser', False):
                return view_func(request, *args, **kwargs)

            # Ambil grup user - pakai go_user.id
            try:
                user_groups = set(
                    GoUserGroups.objects.filter(go_user=go_user)
                    .values_list('go_group__name', flat=True)
                )
                # Bersihkan spasi (untuk kasus 'Pejabat Pembuat Komitmen ')
                user_groups = {g.strip() for g in user_groups}
            except Exception:
                user_groups = set(getattr(request, 'go_groups', []))
                user_groups = {g.strip() for g in user_groups}

            allowed_set = {r.strip() for r in allowed_roles}

            if not user_groups.intersection(allowed_set):
                messages.error(request, f"Anda tidak memiliki hak akses. Butuh role: {', '.join(allowed_roles)}")
                return redirect("lawang")
                
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def permission_required(codename):
    """
    Cek apakah user punya permission codename tertentu
    Contoh: @permission_required('can_add_user')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            go_user = getattr(request, 'go_user', None) or getattr(request, 'user', None)
            
            if not go_user:
                messages.error(request, "Sesi tidak valid.")
                return redirect("lawang")

            # Superuser selalu boleh
            if getattr(go_user, 'is_superuser', False):
                return view_func(request, *args, **kwargs)
            
            perms = getattr(request, 'go_permissions', [])
            # Kalau kosong, coba ambil dari session Django
            if not perms:
                perms = request.session.get('user_permissions', [])

            if codename not in perms:
                messages.error(request, f"Tidak punya permission: {codename}")
                return redirect("lawang")
                
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
