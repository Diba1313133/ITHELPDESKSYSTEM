
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required, user_passes_test, permission_required
from django.views.decorators.http import require_http_methods
from .forms import ClientProfileForm
from .models import CustomUser

@login_required
@require_http_methods(["GET", "POST"])
def client_profile_edit(request):
    if request.user.role != 'client':
        return HttpResponseForbidden("You do not have permission to edit this profile.")
    if request.method == 'POST':
        form = ClientProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('core:dashboard')
    else:
        form = ClientProfileForm(instance=request.user)
    return render(request, 'core/client_profile_edit.html', {'form': form})
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Count
from .forms import TicketForm, TicketUpdateForm, TicketAttachmentForm, TicketCommentForm, ClientRegisterForm, StaffCreateForm
from .models import Ticket, TicketAttachment, TicketComment
from .forms import ClientRegisterForm


def is_staff(user):
    return user.role == 'staff' or user.is_superuser


def staff_required(view_func):
    decorated_view_func = login_required(user_passes_test(lambda u: u.role == 'staff'))(view_func)
    return decorated_view_func


@login_required
def dashboard(request):
    user = request.user

    if user.is_superuser:  # Admin should see ALL tickets
        tickets = Ticket.objects.all()
    elif user.role == 'staff':
        tickets = Ticket.objects.filter(assigned_to=user)
    else:  # client
        tickets = Ticket.objects.filter(created_by=user)

    context = {
        'tickets': tickets,
        'total_tickets': tickets.count(),
        'open_tickets': tickets.filter(status='open').count(),
        'in_progress_tickets': tickets.filter(status='in_progress').count(),
        'resolved_tickets': tickets.filter(status='resolved').count(),
        'closed_tickets': tickets.filter(status='closed').count(),
        'user_role': user.role,
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    comments = ticket.comments.all().order_by('-created_at')
    attachments = ticket.attachments.all() if hasattr(ticket, 'attachments') else []

    # Permission check
    if not (
        request.user.is_superuser or
        (request.user.role == 'client' and ticket.created_by == request.user) or
        (request.user.role == 'staff' and ticket.assigned_to == request.user)
    ):
        raise PermissionDenied("You don't have permission to view that ticket.")

    if request.method == 'POST':
        form = TicketCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.ticket = ticket
            comment.author = request.user
            comment.save()
            messages.success(request, "Comment added.")
            return redirect('core:ticket_detail', pk=ticket.pk)
    else:
        form = TicketCommentForm()

    comment_disabled = False
    automated_message = None
    if ticket.status == 'closed' and request.user.role == 'client' and ticket.created_by == request.user:
        comment_disabled = True
        # Find the latest automated message if present
        for c in comments:
            if c.content == "We're done, if you have other issues please create another ticket.":
                automated_message = c.content
                break
    return render(request, 'core/ticket_detail.html', {
        'ticket': ticket,
        'comments': comments,
        'form': form,
        'attachments': attachments,
        'comment_disabled': comment_disabled,
        'automated_message': automated_message
    })


@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def ticket_create(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        file = request.FILES.get('file')
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            ticket.save()
            # Handle file attachment if provided
            if file:
                from .models import TicketAttachment
                TicketAttachment.objects.create(
                    ticket=ticket,
                    uploaded_by=request.user,
                    file=file
                )
            # Send email to client
            from django.core.mail import send_mail
            subject = f"Ticket #{ticket.id} Received: {ticket.title}"
            message = (
                f"Dear {request.user.username},\n\n"
                f"We have received your complaint (Ticket ID: {ticket.id}). Our team is now working on it.\n\n"
                f"Ticket Details:\nTitle: {ticket.title}\nCategory: {ticket.category}\nDescription: {ticket.description}\n\n"
                "Thank you for contacting support."
            )
            send_mail(
                subject,
                message,
                None,  # Use DEFAULT_FROM_EMAIL
                [request.user.email],
                fail_silently=True
            )
            messages.success(request, f"Ticket created successfully. An email confirmation has been sent to {request.user.email}.")
            return redirect('core:dashboard')
    else:
        form = TicketForm()
    return render(request, 'core/ticket_create.html', {'form': form})


@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def ticket_update(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    # Only superusers can edit tickets
    if not request.user.is_superuser:
        raise PermissionDenied("You don't have permission to update this ticket.")

    if request.method == 'POST':
        form = TicketUpdateForm(request.POST, instance=ticket, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Ticket updated successfully.")
            return redirect('core:ticket_detail', pk=ticket.pk)
    else:
        form = TicketUpdateForm(instance=ticket, user=request.user)

    return render(request, 'core/ticket_update.html', {'form': form, 'ticket': ticket})


@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def ticket_delete(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    # Check permissions
    if not (request.user.is_superuser or 
            (request.user.role == 'staff' and ticket.assigned_to == request.user) or
            (request.user.role == 'client' and ticket.created_by == request.user)):
        raise PermissionDenied("You don't have permission to delete this ticket.")
    
    if request.method == 'POST':
        ticket.delete()
        messages.success(request, "Ticket deleted successfully.")
        return redirect("core:dashboard")
    
    return render(request, 'core/ticket_confirm_delete.html', {'ticket': ticket})


@login_required
@require_http_methods(["POST"])
@csrf_protect
def resolve_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Permission check
    if not (request.user.role == "staff" and ticket.assigned_to == request.user):
        raise PermissionDenied("You don't have permission to resolve this ticket.")

    ticket.status = Ticket.STATUS_RESOLVED
    ticket.save()
    messages.success(request, "Ticket marked as resolved.")
    return redirect('core:ticket_detail', pk=ticket.pk)


@login_required
@require_http_methods(["POST"])
@csrf_protect
def close_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Permission check - only staff assigned to ticket or admin can close
    if not (request.user.is_superuser or 
            (request.user.role == "staff" and ticket.assigned_to == request.user)):
        raise PermissionDenied("You don't have permission to close this ticket.")

    ticket.status = 'closed'
    ticket.save()
    # Add automated comment from system
    from .models import TicketComment
    TicketComment.objects.create(
        ticket=ticket,
        author=request.user,
        content="We're done, if you have other issues please create another ticket."
    )
    messages.success(request, "Ticket closed successfully.")
    return redirect('core:ticket_detail', pk=ticket.pk)


@login_required
@require_http_methods(["POST"])
@csrf_protect
def ticket_add_attachment(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    
    # Permission check
    if not (request.user.is_superuser or 
            (request.user.role == 'staff' and ticket.assigned_to == request.user) or
            (request.user.role == 'student' and ticket.created_by == request.user)):
        raise PermissionDenied("You don't have permission to add attachments to this ticket.")
    
    if request.method == 'POST' and request.FILES.get('file'):
        form = TicketAttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            attachment = form.save(commit=False)
            attachment.ticket = ticket
            attachment.uploaded_by = request.user
            attachment.save()
            messages.success(request, "Attachment uploaded successfully.")
        else:
            messages.error(request, "Invalid attachment. Please check file type and size.")
    
    return redirect('core:ticket_detail', pk=ticket.pk)


@require_http_methods(["GET", "POST"])
@csrf_protect
def register_client(request):
    if request.method == "POST":
        form = ClientRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully! Please log in.")
            return redirect("login")
    else:
        form = ClientRegisterForm()  # <-- Use your custom form here

    return render(request, "core/register_client.html", {"form": form})
@login_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["GET", "POST"])
@csrf_protect
def create_staff(request):
    if request.method == "POST":
        form = StaffCreateForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = "staff"
            user.save()
            messages.success(request, "Staff account created successfully.")
            return redirect("core:dashboard")
    else:
        form = StaffCreateForm()
    
    return render(request, "core/create_staff.html", {"form": form})


@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_dashboard(request):
    """Admin dashboard with system overview"""
    from .models import CustomUser
    
    context = {
        'total_tickets': Ticket.objects.count(),
        'open_tickets': Ticket.objects.filter(status='open').count(),
        'in_progress_tickets': Ticket.objects.filter(status='in_progress').count(),
        'resolved_tickets': Ticket.objects.filter(status='resolved').count(),
        'closed_tickets': Ticket.objects.filter(status='closed').count(),
        'unassigned_tickets': Ticket.objects.filter(assigned_to__isnull=True, status='open').count(),
        'total_students': CustomUser.objects.filter(role='student').count(),
        'total_staff': CustomUser.objects.filter(role='staff').count(),
        'recent_tickets': Ticket.objects.all().order_by('-created_at')[:10],
        'recent_users': CustomUser.objects.all().order_by('-date_joined')[:5],
        'total_clients': CustomUser.objects.filter(role='client').count(),
    }
    return render(request, 'core/admin_dashboard.html', context)


@login_required
@user_passes_test(lambda u: u.is_superuser)
def manage_users(request):
    """Admin view to manage all users"""
    from .models import CustomUser
    
    if request.method == 'POST':
        action = request.POST.get('action')
        user_id = request.POST.get('user_id')
        
        if action and user_id:
            try:
                user = CustomUser.objects.get(id=user_id)
                if action == 'activate':
                    user.is_active = True
                    user.save()
                    messages.success(request, f"User {user.username} activated successfully.")
                elif action == 'deactivate':
                    user.is_active = False
                    user.save()
                    messages.success(request, f"User {user.username} deactivated successfully.")
                elif action == 'delete':
                    user.delete()
                    messages.success(request, f"User {user.username} deleted successfully.")
                elif action == 'change_role':
                    new_role = request.POST.get('new_role')
                    if new_role in ['student', 'staff']:
                        user.role = new_role
                        user.save()
                        messages.success(request, f"User {user.username} role changed to {new_role}.")
            except CustomUser.DoesNotExist:
                messages.error(request, "User not found.")
    
    users = CustomUser.objects.all().order_by('-date_joined')
    context = {
        'users': users,
        'student_count': users.filter(role='student').count(),
        'staff_count': users.filter(role='staff').count(),
        'client_count': users.filter(role='client').count(),
        'active_count': users.filter(is_active=True).count(),
        'inactive_count': users.filter(is_active=False).count(),
    }
    return render(request, 'core/manage_users.html', context)




@login_required
def manage_tickets(request):
    """Admin view to manage and assign tickets"""
    
    if request.method == 'POST':
        action = request.POST.get('action')
        ticket_id = request.POST.get('ticket_id')
        
        if action and ticket_id:
            try:
                ticket = Ticket.objects.get(id=ticket_id)
                if action == 'assign':
                    staff_id = request.POST.get('staff_id')
                    if staff_id:
                        staff = CustomUser.objects.get(id=staff_id, role='staff')
                        ticket.assigned_to = staff
                        ticket.save()
                        messages.success(request, f"Ticket '{ticket.title}' assigned to {staff.username}.")
                elif action == 'change_status':
                    new_status = request.POST.get('new_status')
                    if new_status in ['open', 'in_progress', 'resolved', 'closed']:
                        ticket.status = new_status
                        ticket.save()
                        messages.success(request, f"Ticket '{ticket.title}' status changed to {new_status}.")
            except (Ticket.DoesNotExist, CustomUser.DoesNotExist):
                messages.error(request, "Ticket or user not found.")
    
    status = request.GET.get('status')
    assigned = request.GET.get('assigned')
    mine = request.GET.get('mine')
    tickets = Ticket.objects.all().order_by('-created_at')
    if assigned == 'me' and request.user.role == 'staff':
        tickets = tickets.filter(assigned_to=request.user)
    if mine == '1' and request.user.role == 'client':
        tickets = tickets.filter(created_by=request.user)
    if status == 'open':
        tickets = tickets.filter(status='open')
    elif status == 'in_progress':
        tickets = tickets.filter(status='in_progress')
    elif status == 'resolved':
        tickets = tickets.filter(status='resolved')
    elif status == 'closed':
        tickets = tickets.filter(status='closed')
    elif status == 'unassigned':
        tickets = tickets.filter(assigned_to__isnull=True, status='open')
    staff_members = CustomUser.objects.filter(role='staff', is_active=True)
    
    context = {
        'tickets': tickets,
        'staff_members': staff_members,
        'unassigned_tickets': tickets.filter(assigned_to__isnull=True, status='open'),
        'open_tickets': tickets.filter(status='open'),
        'in_progress_tickets': tickets.filter(status='in_progress'),
        'resolved_tickets': tickets.filter(status='resolved'),
        'closed_tickets': tickets.filter(status='closed'),
    }
    return render(request, 'core/manage_tickets.html', context)


@login_required
@user_passes_test(lambda u: u.role == 'staff')
def staff_dashboard(request):
    """Staff dashboard with assigned tickets"""
    user = request.user
    assigned_tickets = Ticket.objects.filter(assigned_to=user)
    
    context = {
        'assigned_tickets': assigned_tickets,
        'open_tickets': assigned_tickets.filter(status='open').count(),
        'in_progress_tickets': assigned_tickets.filter(status='in_progress').count(),
        'resolved_tickets': assigned_tickets.filter(status='resolved').count(),
        'closed_tickets': assigned_tickets.filter(status='closed').count(),
        'recent_tickets': assigned_tickets.order_by('-updated_at')[:5],
    }
    return render(request, 'core/staff_dashboard.html', context)
    