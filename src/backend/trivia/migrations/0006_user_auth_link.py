import django.db.models.deletion
from django.conf import settings
from django.contrib.auth.hashers import identify_hasher
from django.db import migrations, models


def backfill_auth_users(apps, schema_editor):
    """Give every existing trivia.User a Django auth user, keeping its password if valid."""
    TriviaUser = apps.get_model("trivia", "User")
    AuthUser = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    taken = set(AuthUser.objects.values_list("username", flat=True))
    taken_lower = {name.lower() for name in taken}

    for profile in TriviaUser.objects.filter(auth_user__isnull=True).order_by("id"):
        username = profile.username
        if username.lower() in taken_lower:
            # Never merge into a pre-existing auth account (e.g. the admin superuser).
            suffix = f"-t{profile.id}"
            username = profile.username[: 150 - len(suffix)] + suffix
        auth_user = AuthUser(username=username, email=profile.email, is_active=profile.is_active)
        try:
            identify_hasher(profile.password_hash)
            auth_user.password = profile.password_hash
        except ValueError:
            auth_user.password = "!" + "x" * 39  # unusable; user must be re-issued a password
        auth_user.save()
        taken_lower.add(username.lower())
        profile.auth_user_id = auth_user.pk
        profile.password_hash = ""
        profile.save(update_fields=["auth_user", "password_hash"])


class Migration(migrations.Migration):
    dependencies = [
        ("trivia", "0005_anonymous_attempt_state"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="password_hash",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="user",
            name="auth_user",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="trivia_profile",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(backfill_auth_users, migrations.RunPython.noop),
    ]
