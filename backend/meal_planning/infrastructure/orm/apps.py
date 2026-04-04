from django.apps import AppConfig


class OrmConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "meal_planning.infrastructure.orm"
    label = "meal_planning_infra_orm"
    verbose_name = "Meal planning (ORM)"
