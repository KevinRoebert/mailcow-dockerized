import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from jinja2 import Environment, FileSystemLoader, StrictUndefined


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "mailcow_nginx_bootstrap", ROOT / "data/Dockerfiles/nginx/bootstrap.py"
)
bootstrap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bootstrap)


class UiIsolationTemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jinja = Environment(
            loader=FileSystemLoader(ROOT / "data/conf/nginx/templates"),
            undefined=StrictUndefined,
        )

    def render(self, overrides=None, htpasswd=False):
        env = {"MAILCOW_HOSTNAME": "mail.example.test"}
        if overrides:
            env.update(overrides)
        patches = [
            patch.dict(os.environ, env, clear=True),
            patch.object(bootstrap.os, "listdir", return_value=[]),
        ]
        if htpasswd:
            patches.extend(
                [
                    patch.object(bootstrap.os.path, "isfile", return_value=True),
                    patch.object(bootstrap.os.path, "getsize", return_value=64),
                ]
            )
        for active_patch in patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)
        variables = bootstrap.prepare_template_vars()
        return (
            self.jinja.get_template("nginx.conf.j2").render(variables),
            self.jinja.get_template("sites-default.conf.j2").render(variables),
        )

    def assertValid(self, overrides=None, htpasswd=False):
        return self.render(overrides, htpasswd)

    def test_default_preserves_shared_public_ui(self):
        nginx, sites = self.assertValid()
        self.assertNotIn("UI Private", nginx)
        self.assertNotIn('auth_basic "Mailcow UI"', nginx)
        self.assertNotIn("deny all;", nginx)
        self.assertNotIn("Credentials-, token- or hash-protected", sites)
        self.assertNotIn("~*^/SOGo/dav", nginx)

    def test_auth_only_keeps_listener_and_protects_ui(self):
        nginx, sites = self.assertValid({"UI_AUTH_BASIC": "y"}, htpasswd=True)
        self.assertNotIn("listen 8443 ssl;", nginx)
        self.assertIn('auth_basic "Mailcow UI";', nginx)
        self.assertNotIn("deny all;", nginx)
        self.assertIn("allow all;", sites)
        self.assertIn("auth_basic off;", sites)
        self.assertIn("~*^/SOGo/dav(?:[/?]|$) $http_authorization;", nginx)
        self.assertIn('~*^/SOGo(?:[/.?]|$) "";', nginx)

    def test_private_listener_denies_public_ui(self):
        nginx, sites = self.assertValid({"UI_HTTPS_PORT": "8443"})
        self.assertIn("listen 8443 ssl;", nginx)
        self.assertIn("deny all;", nginx)
        self.assertNotIn('auth_basic "Mailcow UI"', nginx)
        self.assertIn("auth_basic off;", sites)
        self.assertNotIn("~*^/SOGo/dav", nginx)

    def test_combined_listener_applies_cidr_and_basic_auth(self):
        nginx, _ = self.assertValid(
            {
                "UI_HTTPS_PORT": "8443",
                "UI_ALLOW_FROM": "10.8.0.0/24, fd00::/8",
                "UI_AUTH_BASIC": "yes",
            },
            htpasswd=True,
        )
        self.assertIn("allow 10.8.0.0/24;", nginx)
        self.assertIn("allow fd00::/8;", nginx)
        self.assertIn("deny all;", nginx)
        self.assertIn('auth_basic "Mailcow UI";', nginx)

    def test_host_allowlist_entry_becomes_single_host_network(self):
        nginx, _ = self.assertValid(
            {"UI_HTTPS_PORT": "8443", "UI_ALLOW_FROM": "10.8.0.4"}
        )
        self.assertIn("allow 10.8.0.4/32;", nginx)

    def test_public_dynamic_endpoints_cover_direct_and_extensionless_paths(self):
        _, sites = self.assertValid({"UI_HTTPS_PORT": "8443"})
        for endpoint in (
            "json_api",
            "resource",
            "reset-password",
            "f2b-banlist",
            "qhandler",
            "oauth/token",
            "oauth/profile",
            "inc/ajax/qitem_details",
        ):
            self.assertIn(endpoint, sites)
        self.assertIn("location ~ ^/sogo-auth(?:\\.php)?$", sites)
        self.assertIn('if ($realip_remote_addr != "127.0.0.1")', sites)
        self.assertNotIn("allow 127.0.0.1;", sites)

    def test_invalid_or_reserved_private_ports_are_rejected(self):
        for port in ("0", "65536", "abc", "443", "00443", "8081", "9081", "9082", "65510", "065510"):
            with self.subTest(port=port):
                with self.assertRaisesRegex(ValueError, "UI_HTTPS_PORT"):
                    self.assertValid({"UI_HTTPS_PORT": port})

    def test_invalid_allowlist_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "UI_ALLOW_FROM"):
            self.assertValid({"UI_ALLOW_FROM": "not-a-network"})

    def test_basic_auth_requires_nonempty_file(self):
        with self.assertRaisesRegex(ValueError, "ui.htpasswd"):
            self.assertValid({"UI_AUTH_BASIC": "y"})


if __name__ == "__main__":
    unittest.main()
