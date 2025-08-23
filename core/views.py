from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .forms import CustomUserCreationForm
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from .models import Profile, FileShare

from django.contrib.auth.decorators import login_required
from .models import EncryptedFile

from django.core.files.base import ContentFile
from .models import EncryptedFile
from .models import Folder, EncryptedFile
from django.http import JsonResponse, Http404, HttpResponse
from django.views.decorators.http import require_GET
from .utils import encrypt_file, rsa_encrypt, serialize_public_key, generate_rsa_keys, serialize_private_key, load_public_key
from django.db.models import Q
from django.urls import reverse
import os


def landing(request):
    return render(request, 'landing.html')


# # views.py
# def signup_view(request):
#     if request.method == 'POST':
#         form = CustomUserCreationForm(request.POST)
#         password1 = request.POST.get('password1')
#         password2 = request.POST.get('password2')

#         if not password1 or not password2:
#             messages.error(request, 'Password is required.')
#             return render(request, 'account/signup.html', {'form': form})

#         if password1 != password2:
#             messages.error(request, 'Passwords do not match.')
#             return render(request, 'account/signup.html', {'form': form})

#         if form.is_valid():
#             # Save the User
#             user = form.save()  # This saves the User

#             # Generate RSA keys
#             private_key, public_key = generate_rsa_keys()

#             # Serialize keys
#             public_key_pem = serialize_public_key(public_key)
#             encrypted_private_key = serialize_private_key(private_key, password=password1.encode())

#             # Get or create the Profile
#             profile, created = Profile.objects.get_or_create(user=user)

#             # Save keys to Profile
#             profile.public_key = public_key_pem
#             profile.private_key_encrypted = encrypted_private_key
#             profile.save()

#             # Set the user's password securely
#             login(request, user)
#             messages.success(request, 'Account created successfully. You can now log in.')
            
#             return redirect('login')
#         else:
#             messages.error(request, 'Please correct the errors below.')
#     else:
#         form = CustomUserCreationForm()

#     return render(request, 'account/signup.html', {'form': form})





def signup_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        
        if form.is_valid():
            user = form.save()  # Saves user (including username, email)

            password1 = form.cleaned_data.get('password1')

            # Generate RSA keys
            private_key, public_key = generate_rsa_keys()

            # Serialize keys
            public_key_pem = serialize_public_key(public_key)
            encrypted_private_key = serialize_private_key(private_key, password=password1.encode())

            # Get or create Profile
            profile, created = Profile.objects.get_or_create(user=user)
            profile.public_key = public_key_pem
            profile.private_key_encrypted = encrypted_private_key
            profile.save()

            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('login')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomUserCreationForm()

    return render(request, 'account/signup.html', {'form': form})



def custom_password_reset(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        q1 = request.POST.get('security_question1')
        a1 = request.POST.get('answer1')
        q2 = request.POST.get('security_question2')
        a2 = request.POST.get('answer2')
        new_password = request.POST.get('new_password')

        try:
            user = User.objects.get(username=username)
            profile = user.profile

            if (profile.security_question1 == q1 and profile.security_answer1.lower() == a1.lower() and
                profile.security_question2 == q2 and profile.security_answer2.lower() == a2.lower()):
                
                user.password = make_password(new_password)
                user.save()
                messages.success(request, 'Password has been reset successfully.')
                return redirect('login')
            else:
                messages.error(request, 'Security questions or answers do not match.')
        except User.DoesNotExist:
            messages.error(request, 'User does not exist.')
        except Profile.DoesNotExist:
            messages.error(request, 'Security information not found for this user.')

    return render(request, 'account/password_reset.html')



def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = AuthenticationForm()
    return render(request, 'account/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# MAIN
@login_required
def create_folder(request):
    if request.method == 'POST':
        name = request.POST.get('name').strip()
        parent_id = request.POST.get('parent_id')

        if not name:
            messages.error(request, "Folder name is required.")
            return redirect('dashboard')

        parent = None
        if parent_id:
            parent = get_object_or_404(Folder, id=parent_id, owner=request.user)

        # Avoid duplicates
        if Folder.objects.filter(owner=request.user, name=name, parent=parent).exists():
            messages.warning(request, f"A folder named '{name}' already exists here.")
        else:
            Folder.objects.create(owner=request.user, name=name, parent=parent)
            messages.success(request, f"Folder '{name}' created!")

    return redirect('dashboard')


@login_required
def dashboard(request):
    # Get root folders (no parent)
    root_folders = Folder.objects.filter(owner=request.user, parent=None).prefetch_related('files', 'children')
    all_files = EncryptedFile.objects.filter(owner=request.user, folder=None)  # Files not in any folder

    # Pass folder tree or flat list
    return render(request, 'dashboard/dashboard.html', {
        'root_folders': root_folders,
        'all_files': all_files,
    })


@login_required
def view_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, owner=request.user)
    subfolders = folder.children.all()
    files = folder.files.all()
    breadcrumbs = []
    f = folder
    while f:
        breadcrumbs.append(f)
        f = f.parent
    breadcrumbs.reverse()

    return render(request, 'dashboard/folder_detail.html', {
        'folder': folder,
        'subfolders': subfolders,
        'files': files,
        'breadcrumbs': breadcrumbs
    })


# views.py
def upload_file(request):
    # Manual login check for AJAX safety
    if not request.user.is_authenticated:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Authentication required.'}, status=401)
        return redirect('login')

    if request.method == 'POST':
        files = request.FILES.getlist('file')
        folder_id = request.POST.get('folder')
        folder = None
        if folder_id:
            try:
                folder = Folder.objects.get(id=folder_id, owner=request.user)
            except Folder.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'Invalid folder.'}, status=400)
                messages.error(request, 'Invalid folder.')
                return redirect('upload_file')

        uploaded = []
        failed = []
        print(f"Uploading {len(files)} files to folder: {folder.name if folder else 'None'}")
        for uploaded_file in files:
            try:
                encrypted_data, fernet_key = encrypt_file(uploaded_file)

                enc_file = EncryptedFile(
                    owner=request.user,
                    file_name=uploaded_file.name,
                    file_size=uploaded_file.size,
                    folder=folder,
                    fernet_key=fernet_key,
                    status='Encrypted'
                )
                enc_file.encrypted_file.save(
                    f"{uploaded_file.name}.enc",
                    ContentFile(encrypted_data)
                )
                print(f"File {uploaded_file.name} encrypted successfully.")
                enc_file.save()
                uploaded.append({
                    'name': uploaded_file.name,
                    'size': uploaded_file.size
                })

            except Exception as e:
                print(f"Error uploading {uploaded_file.name}: {str(e)}")
                failed.append(f"{uploaded_file.name}: {str(e)}")
        print(f"Upload complete. Uploaded: {len(uploaded)}, Failed: {len(failed)}")
        # Always return JSON for AJAX
        return JsonResponse({
            'success': True,
            'uploaded': uploaded,
            'failed': failed,
        })
        # if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        #     print(f"Uploaded: {len(uploaded)}, Failed: {len(failed)}")
        #     return JsonResponse({
        #         'success': True,
        #         'uploaded': uploaded,
        #         'failed': failed,
        #     })
        
        # print(f"Regular POST request, redirecting with messages.")
        # # Regular POST
        # if uploaded:
        #     messages.success(request, f'{len(uploaded)} file(s) uploaded and encrypted! 🔒')
        # for err in failed:
        #     messages.error(request, err)
        # return redirect('uploaded_files')

    folders = Folder.objects.filter(owner=request.user)
    return render(request, 'dashboard/upload.html', {'folders': folders})



# views.py
@login_required
def share_file(request, file_id):
    file = get_object_or_404(EncryptedFile, id=file_id, owner=request.user)
    users = User.objects.exclude(id=request.user.id)

    if request.method == 'POST':
        print(f"Sharing file {file.file_name} with selected users...")
        selected_user_ids = request.POST.getlist('users')
        if not selected_user_ids:
            messages.error(request, "No users selected.")
            return redirect('share_file', file_id=file.id)

        shared_count = 0
        for uid in selected_user_ids:
            print(f"Processing user ID: {uid}")
            try:
                user = get_object_or_404(User, id=uid)
                print(f"Found user: {user.username} (ID: {uid})")

                # Safely access profile
                print("Before accessing profile for user:", user.username)
                try:
                    
                    profile = user.profile
                    print("Attempting to load profile for user:", user.profile)
                    if not profile.public_key:
                        print(f"User {user.username} has no public key.")
                        messages.warning(request, f"{user.username} has no public key.")
                        continue
                    public_key_pem = profile.public_key
                    
                except AttributeError:  # Handles both DoesNotExist and no profile
                    print(f"Profile not found for user {user.username}.")
                    messages.warning(request, f"No profile for {user.username}.")
                    continue

                public_key = load_public_key(public_key_pem)

                if not file.fernet_key:
                    messages.warning(request, f"Missing encryption key for {file.file_name}.")
                    continue

                encrypted_key = rsa_encrypt(file.fernet_key, public_key)
                print("Before creating FileShare, encrypted_key type:", type(encrypted_key))
                FileShare.objects.create(
                    file=file,
                    shared_by=request.user,
                    shared_to=user,
                    encryption_key=encrypted_key
                )
                shared_count += 1
                print(f"✅ Successfully shared {file.file_name} with {user.username} (ID: {uid})")

            except Exception as e:
                print(f"❌ Error sharing with user {uid}: {e}")
                import traceback
                print(traceback.format_exc())
                messages.warning(request, f"Failed to share with {user.username}: {str(e)}")

        print(f"Total users shared with: {shared_count}")
        if shared_count > 0:
            file.status = 'Shared'
            file.save()
            messages.success(request, f"File shared securely with {shared_count} user(s)! 🎉")
        return redirect('uploaded_files')

    return render(request, 'dashboard/share_file.html', {'file': file, 'users': users})



@login_required
def uploaded_files(request):
    files = EncryptedFile.objects.filter(owner=request.user).order_by('-uploaded_at')
    return render(request, 'dashboard/uploaded_files.html', {'files': files})


@login_required
def delete_file(request, file_id):
    file = get_object_or_404(EncryptedFile, id=file_id, owner=request.user)
    file_name = file.file_name
    file.delete()
    messages.success(request, f'🗑️ File "{file_name}" deleted.')
    return redirect(request.META.get('HTTP_REFERER', 'uploaded_files'))




@login_required
def shared_files_view(request):
    # Incoming: Files shared WITH me
    incoming_shares = FileShare.objects.filter(
        shared_to=request.user,
        revoked=False
    ).select_related('file', 'file__owner', 'shared_by').order_by('-shared_at')

    # Outgoing: Files I shared WITH others
    outgoing_shares = FileShare.objects.filter(
        shared_by=request.user
    ).select_related('file', 'shared_to').order_by('-shared_at')

    # Group outgoing by file, but keep user + share.id together
    grouped_outgoing = {}
    for share in outgoing_shares:
        if share.file.id not in grouped_outgoing:
            grouped_outgoing[share.file.id] = {
                'file': share.file,
                'shared_with_ids': [],  # List of (user, share_id)
            }
        grouped_outgoing[share.file.id]['shared_with_ids'].append((share.shared_to, share.id))

    context = {
        'incoming_shares': incoming_shares,
        'outgoing_groups': grouped_outgoing.values(),
    }

    return render(request, 'dashboard/shared_files.html', context)



@login_required
def download_shared_file(request, share_id):
    share = get_object_or_404(FileShare, id=share_id, shared_to=request.user, revoked=False, can_download=True)
    
    encrypted_file = share.file.encrypted_file
    if not encrypted_file:
        raise Http404("File not found.")

    response = HttpResponse(encrypted_file, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{share.file.file_name}.enc"'
    share.is_downloaded = True
    share.save()
    return response




@login_required
def remove_received_share(request, share_id):
    share = get_object_or_404(FileShare, id=share_id, shared_to=request.user)
    share.delete()  # Or set a "hidden" flag later
    messages.success(request, "Removed shared file from your list.")
    return redirect('shared_files')



@login_required
def revoke_share(request, share_id):
    share = get_object_or_404(FileShare, id=share_id, shared_by=request.user)
    share.revoked = True
    share.can_download = False
    share.save()
    messages.success(request, f"Access revoked for '{share.shared_to.username}'.")
    return redirect('shared_files')



@require_GET
@login_required
def search_users(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'users': []})

    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(email__icontains=query)
    ).exclude(id=request.user.id)[:10]

    results = [
        {'id': u.id, 'username': u.username, 'email': u.email}
        for u in users
    ]
    return JsonResponse({'users': results})