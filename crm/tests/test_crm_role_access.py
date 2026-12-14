from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from crm.api.dashboard import _get_dashboard_user_scope
from crm.utils import crm_user_only, is_crm_user, is_sales_user, sales_user_only


TEST_USER = "crm-role-test@example.com"


class TestCRMRoleAccess(FrappeTestCase):

        def test_sales_roles_have_sales_and_crm_access(self):
                for role in ("Sales User", "Sales Manager"):
                        with self.subTest(role=role):
                                with patch.object(frappe, "get_roles", return_value=[role]):
                                        self.assertTrue(is_sales_user(TEST_USER))
                                        self.assertTrue(is_crm_user(TEST_USER))

        def test_admissions_roles_have_crm_but_not_sales_access(self):
                roles = (
                        "Admissions Officer",
                        "Admissions Reviewer",
                        "Technical Administrator",
                )
                for role in roles:
                        with self.subTest(role=role):
                                with patch.object(frappe, "get_roles", return_value=[role]):
                                        self.assertFalse(is_sales_user(TEST_USER))
                                        self.assertTrue(is_crm_user(TEST_USER))

        def test_system_manager_has_crm_but_not_sales_access(self):
                with patch.object(frappe, "get_roles", return_value=["System Manager"]):
                        self.assertFalse(is_sales_user(TEST_USER))
                        self.assertTrue(is_crm_user(TEST_USER))

        def test_unrecognized_role_has_no_crm_or_sales_access(self):
                with patch.object(frappe, "get_roles", return_value=["Guest"]):
                        self.assertFalse(is_sales_user(TEST_USER))
                        self.assertFalse(is_crm_user(TEST_USER))

        def test_administrator_has_both_access_types(self):
                self.assertTrue(is_sales_user("Administrator"))
                self.assertTrue(is_crm_user("Administrator"))

        def test_sales_only_decorator_allows_sales_roles(self):
                endpoint = sales_user_only(lambda: "allowed")
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        for role in ("Sales User", "Sales Manager"):
                                with self.subTest(role=role):
                                        with patch.object(frappe, "get_roles", return_value=[role]):
                                                self.assertEqual(endpoint(), "allowed")

        def test_sales_only_decorator_rejects_admissions_and_system_manager(self):
                endpoint = sales_user_only(lambda: "should not execute")
                roles = (
                        "Admissions Officer",
                        "Admissions Reviewer",
                        "Technical Administrator",
                        "System Manager",
                )
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        for role in roles:
                                with self.subTest(role=role):
                                        with patch.object(frappe, "get_roles", return_value=[role]):
                                                with self.assertRaises(frappe.PermissionError):
                                                        endpoint()

        def test_crm_decorator_allows_admissions_and_system_manager(self):
                endpoint = crm_user_only(lambda: "allowed")
                roles = (
                        "Admissions Officer",
                        "Admissions Reviewer",
                        "Technical Administrator",
                        "System Manager",
                )
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        for role in roles:
                                with self.subTest(role=role):
                                        with patch.object(frappe, "get_roles", return_value=[role]):
                                                self.assertEqual(endpoint(), "allowed")

        def test_admissions_officer_dashboard_is_scoped_to_self(self):
                for roles in (
                        ["Admissions Officer"],
                        ["Admissions Officer", "Sales User"],
                        ["Admissions Officer", "Sales Manager"],
                ):
                        with self.subTest(roles=roles):
                                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                                        with patch.object(frappe, "get_roles", return_value=roles):
                                                self.assertEqual(
                                                        _get_dashboard_user_scope("other@example.com"),
                                                        TEST_USER,
                                                )

        def test_admissions_reviewer_can_request_dashboard_scope(self):
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        with patch.object(frappe, "get_roles", return_value=["Admissions Reviewer"]):
                                self.assertEqual(
                                        _get_dashboard_user_scope("other@example.com"),
                                        "other@example.com",
                                )

        def test_technical_administrator_can_request_dashboard_scope(self):
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        with patch.object(frappe, "get_roles", return_value=["Technical Administrator"]):
                                self.assertEqual(
                                        _get_dashboard_user_scope("other@example.com"),
                                        "other@example.com",
                                )

        def test_sales_user_dashboard_is_scoped_to_self(self):
                with patch.object(frappe, "session", frappe._dict(user=TEST_USER)):
                        with patch.object(frappe, "get_roles", return_value=["Sales User"]):
                                self.assertEqual(
                                        _get_dashboard_user_scope("other@example.com"),
                                        TEST_USER,
                                )
