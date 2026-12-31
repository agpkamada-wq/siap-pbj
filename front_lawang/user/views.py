import json
import secrets
from datetime import timedelta
from io import BytesIO

from PIL import Image
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout as auth_logout
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.validators import validate_email
from django.db import connection, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apcore.decorators import custom_session_required
from front_lawang.group.models import GoGroup
from front_lawang.user.models import GoSession
from.models import GoSession as CoreGoSession, GoUser, GoUserGroups

# --- Konstanta ---
MAX_IMAGE_SIZE = 5 * 1024 * 1024 # 5 MB
MAX_IMAGE_PIXELS = 25_000_000
LOGIN_ATTEMPTS = {}

def kompres_gambar(file_gambar, max_lebar=800, max_tinggi=800, kualitas=75):
    try:
        if file_gambar.size > MAX_IMAGE_SIZE:
            raise ValueError(f"Ukuran gambar maksimal {MAX_IMAGE_SIZE/1024/1024}MB")
        img = Image.open(file_gambar)
        if img.width * img.height > MAX_IMAGE_PIXELS:
            raise ValueError("Resolusi gambar terlalu besar")

        if img.mode in ("RGBA", "P", "LA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            img = background
        elif img.mode!= "RGB":
            img = img.convert("RGB")

        img.thumbnail((max_lebar, max_tinggi), Image.Resampling.LANCZOS)
        output = BytesIO()
        img.save(output, format="JPEG", quality=kualitas, optimize=True)
        output.seek(0)
        nama_file = file_gambar.name.rsplit(".", 1)[0] + ".jpg"
        return InMemoryUploadedFile(
            output, "ImageField", nama_file, "image/jpeg", output.getbuffer().nbytes, None
        )
    except Exception as e:
        print(f"Kompres gagal: {e}")
        return None

# ================= LOGIN / LOGOUT =================

def custom_lawang_view(request):
    if request.method == 'POST':
        username_input = request.POST.get('username', '').strip()[:150]
        password_input = request.POST.get('password', '')

        if not username_input or not password_input:
            messages.error(request, 'Username dan password wajib diisi.')
            return render(request, 'lawang.html')

        ip = request.META.get('REMOTE_ADDR', 'unknown')
        attempts = LOGIN_ATTEMPTS.get(ip, {'count': 0, 'time': timezone.now()})
        if attempts['count'] >= 5 and (timezone.now() - attempts['time']).seconds < 300:
            messages.error(request, 'Terlalu banyak percobaan login. Coba lagi 5 menit.')
            return render(request, 'lawang.html')

        user = authenticate(request, username=username_input, password=password_input)

        if user is not None:
            if not user.is_active:
                messages.error(request, 'Akun tidak aktif.')
                return render(request, 'lawang.html')

            LOGIN_ATTEMPTS.pop(ip, None)

            # FIX WAJIB login Django
            login(request, user)

            session_key = secrets.token_hex(32)
            expire_date = timezone.now() + timedelta(days=2)

            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT g.name, p.codename
                    FROM go_group g
                    JOIN go_user_groups ug ON g.id = ug.group_id
                    LEFT JOIN go_group_permission gp ON g.id = gp.group_id
                    LEFT JOIN go_permission p ON p.id = gp.permission_id
                    WHERE ug.user_id = %s
                """, [user.id])
                rows = cursor.fetchall()

            user_groups = list({r[0].strip() for r in rows if r[0]})
            user_permissions = list({r[1] for r in rows if r[1]})

            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['user_groups'] = user_groups
            request.session['user_permissions'] = user_permissions
            request.session.save()

            GoSession.objects.create(
                session_key=session_key,
                session_data=json.dumps(user_permissions),
                expire_date=expire_date,
                go_user=user
            )

            URL_MAPPING = {
                'Pemilik Toko': 'index_user',
                'Admin Pokja': 'index_admin',
                'Pejabat Pembuat Komitmen': 'index_dashboard_ppk',
                #'Kelompok Pemilihan': 'index_pokmil'
                'Kelompok Pemilihan': 'index_front_pokmil'
            }

            target_url = 'index_user'
            for group in user_groups:
                if group in URL_MAPPING:
                    target_url = URL_MAPPING[group]
                    break

            response = redirect(target_url)
            response.set_cookie(
                'go_session_id', session_key,
                httponly=True, secure=not settings.DEBUG,
                samesite='Lax', max_age=172800
            )
            # clear message lama dulu biar logout gak kebawa
            list(messages.get_messages(request))
            messages.success(request, f'Berhasil login sebagai {user.username}')
            return response

        else:
            if ip not in LOGIN_ATTEMPTS or (timezone.now() - LOGIN_ATTEMPTS[ip]['time']).seconds > 300:
                LOGIN_ATTEMPTS[ip] = {'count': 1, 'time': timezone.now()}
            else:
                LOGIN_ATTEMPTS[ip]['count'] += 1
            messages.error(request, 'Username atau password salah.')

    return render(request, 'lawang.html')

def custom_logout_view(request):
    session_key = request.COOKIES.get('go_session_id')
    if session_key:
        GoSession.objects.filter(session_key=session_key).delete()
    auth_logout(request)

    # clear message lama
    list(messages.get_messages(request))
    messages.success(request, 'Berhasil logout.', extra_tags='logout')

    resp = redirect('/')
    resp.delete_cookie('go_session_id')
    return resp

# ================= USER MANAGEMENT =================

@custom_session_required
def index_user(request):
    if 'view_user' not in request.go_permissions:
        messages.error(request, "Anda tidak punya akses halaman user")
        return redirect('index_admin')

    users = GoUser.objects.all().order_by('username')
    groups = GoGroup.objects.all()
    all_user_groups = GoUserGroups.objects.values_list('go_user_id', 'go_group_id')

    user_group_map = {}
    for uid, gid in all_user_groups:
        user_group_map.setdefault(uid, []).append(gid)
    for u in users:
        u.assigned_group_ids = user_group_map.get(u.id, [])

    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        selected_groups = request.POST.getlist('groups')
        try:
            user_id_int = int(user_id)
            selected_groups_int = [int(g) for g in selected_groups]
        except (ValueError, TypeError):
            messages.error(request, "Data grup tidak valid.")
            return redirect('index_user')

        valid_group_ids = set(GoGroup.objects.filter(id__in=selected_groups_int).values_list('id', flat=True))
        if len(valid_group_ids)!= len(selected_groups_int):
            messages.error(request, "Beberapa grup tidak valid.")
            return redirect('index_user')

        target_user = get_object_or_404(GoUser, id=user_id_int)
        with transaction.atomic():
            GoUserGroups.objects.filter(go_user_id=target_user.id).delete()
            GoUserGroups.objects.bulk_create([
                GoUserGroups(go_user_id=target_user.id, go_group_id=g_id)
                for g_id in valid_group_ids
            ])

        messages.success(request, f"Grup untuk user '{target_user.username}' berhasil diperbarui!")
        return redirect('index_user')

    return render(request, 'user/index_user.html', {'users': users, 'groups': groups})

@custom_session_required
@require_http_methods(["GET", "POST"])
def add_user(request):
    if 'add_user' not in request.go_permissions:
        messages.error(request, "Anda tidak memiliki izin menambah user.")
        return redirect('index_user')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()[:150]
        email = request.POST.get('email', '').strip()[:254]
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(request, "Username dan password wajib diisi!")
            return render(request, 'add_user.html')
        if len(password) < 8:
            messages.error(request, "Password minimal 8 karakter!")
            return render(request, 'add_user.html')
        if email:
            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, "Format email tidak valid!")
                return render(request, 'user/add_user.html')
        if GoUser.objects.filter(username=username).exists():
            messages.error(request, f"Username '{username}' sudah digunakan!")
        else:
            GoUser.objects.create_user(username=username, email=email, password=password)
            messages.success(request, f"User '{username}' berhasil ditambahkan!")
            return redirect('index_user')

    return render(request, 'user/add_user.html')

@custom_session_required
@require_http_methods(["GET", "POST"])
def edit_user(request, user_id):
    if 'edit_user' not in request.go_permissions:
        messages.error(request, "Tidak punya izin edit user")
        return redirect('index_user')

    user_obj = get_object_or_404(GoUser, id=user_id)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()[:150]
        email = request.POST.get('email', '').strip()[:254]
        password = request.POST.get('password', '')
        is_active = True if request.POST.get('is_active') else False

        if not username:
            messages.error(request, "Username wajib diisi!")
            return render(request, 'user/edit_user.html', {'user_obj': user_obj})

        if GoUser.objects.filter(username=username).exclude(id=user_obj.id).exists():
            messages.error(request, "Username sudah dipakai user lain!")
            return render(request, 'user/edit_user.html', {'user_obj': user_obj})

        if email:
            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, "Format email tidak valid!")
                return render(request, 'user/edit_user.html', {'user_obj': user_obj})

        if password and len(password) < 8:
            messages.error(request, "Password baru minimal 8 karakter!")
            return render(request, 'user/edit_user.html', {'user_obj': user_obj})

        user_obj.username = username
        user_obj.email = email
        user_obj.is_active = is_active

        if password:
            user_obj.set_password(password)

        user_obj.save()
        messages.success(request, f"User '{user_obj.username}' berhasil diperbarui!")
        return redirect('index_user')

    return render(request, 'user/edit_user.html', {'user_obj': user_obj})


@custom_session_required
@require_http_methods(["POST"])
def delete_user(request, user_id):
    if 'delete_user' not in request.go_permissions:
        messages.error(request, "Tidak punya izin hapus user")
        return redirect('user/index_user')

    if request.go_user.id == int(user_id):
        messages.error(request, "Tidak bisa menghapus akun sendiri!")
        return redirect('index_user')

    user_obj = get_object_or_404(GoUser, id=user_id)
    username = user_obj.username

    with transaction.atomic():
        GoSession.objects.filter(go_user_id=user_id).delete()
        GoUserGroups.objects.filter(go_user_id=user_id).delete()
        user_obj.delete()

    messages.success(request, f"User '{username}' berhasil dihapus!")
    return redirect('index_user')