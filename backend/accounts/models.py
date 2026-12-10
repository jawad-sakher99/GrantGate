from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class Department(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200, unique=True)

    def __str__(self):
        return self.name


class Role(models.TextChoices):
    RESEARCHER = "researcher"
    OFFICER = "officer"
    DEAN = "dean"
    ADMIN = "admin"


class UserManager(BaseUserManager):
    def create_user(self, email, **fields):
        user = self.model(email=self.normalize_email(email), **fields)
        user.set_unusable_password()  # sign-in is OIDC only
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=200)
    role = models.CharField(max_length=20, choices=Role)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT)
    oidc_sub = models.CharField(max_length=255, null=True, blank=True, unique=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "role"]

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values), name="user_role_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(role=Role.ADMIN) | models.Q(department__isnull=False),
                name="user_department_required",
            ),
        ]

    def __str__(self):
        return self.email
