from django.core.management.base import BaseCommand, CommandError

from customers.models import Client, Domain


class Command(BaseCommand):
    help = "Create a sample tenant with schema and primary domain."

    def add_arguments(self, parser):
        parser.add_argument("--schema", required=True, help="Schema name, e.g. tenant1")
        parser.add_argument("--name", required=True, help="Tenant display name")
        parser.add_argument("--domain", required=True, help="Primary domain, e.g. tenant1.localhost")

    def handle(self, *args, **options):
        schema_name = options["schema"].strip()
        tenant_name = options["name"].strip()
        domain_name = options["domain"].strip().lower()

        if schema_name == "public":
            raise CommandError("Schema 'public' is reserved.")

        tenant, created = Client.objects.get_or_create(
            schema_name=schema_name,
            defaults={"name": tenant_name},
        )

        if created:
            tenant.save()
            self.stdout.write(self.style.SUCCESS(f"Created tenant schema '{schema_name}'."))
        else:
            self.stdout.write(self.style.WARNING(f"Tenant schema '{schema_name}' already exists."))

        domain, domain_created = Domain.objects.get_or_create(
            domain=domain_name,
            defaults={"tenant": tenant, "is_primary": True},
        )

        if not domain_created and domain.tenant_id != tenant.pk:
            raise CommandError(f"Domain '{domain_name}' belongs to another tenant.")

        if domain_created:
            self.stdout.write(self.style.SUCCESS(f"Attached domain '{domain_name}'."))
        else:
            self.stdout.write(self.style.WARNING(f"Domain '{domain_name}' already exists."))

        self.stdout.write(self.style.SUCCESS("Sample tenant setup complete."))
