from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
import datetime
from accounts.models import User
from opportunities.models import Opportunity
from applications.models import Application


class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='regular_applicant',
            email='applicant@example.com',
            password='Password123!'
        )
        self.opp = Opportunity.objects.create(
            title="German Research Grant",
            provider="DAAD",
            country="Germany",
            degree_level="masters",
            field_of_study="Computer Science",
            description="Fully funded grant",
            funding_type="fully_funded",
            funding_details="100% covered",
            eligibility_summary="Open to international graduates",
            application_url="https://daad.de",
            official_source_url="https://daad.de",
            deadline=timezone.now() + datetime.timedelta(days=45),
            status="active",
            verification_status="source_verified"
        )
        self.app = Application.objects.create(
            user=self.user,
            opportunity=self.opp,
            status='in_progress'
        )

    def test_applicant_dashboard(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('dashboard:index'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "German Research Grant")
