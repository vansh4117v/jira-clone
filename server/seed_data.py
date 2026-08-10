"""Seed the database by calling the live REST API.

Prereq: the FastAPI server must be running (uvicorn main:app --reload) on BASE_URL.

Usage:
    python seed_data.py

The script is idempotent: if a user/project already exists it logs in / reuses it.
"""

import sys
from datetime import datetime, timedelta

import httpx

BASE_URL = "http://localhost:8000"
TIMEOUT = 30.0

USERS = [
    {"name": "Alice Johnson", "email": "alice@example.com", "password": "alice123"},
    {"name": "Bob Smith", "email": "bob@example.com", "password": "bob123"},
    {"name": "Charlie Brown", "email": "charlie@example.com", "password": "charlie123"},
]

PROJECTS = [
    {
        "name": "Website Redesign",
        "description": "Full redesign of the corporate website",
        "owner": "alice@example.com",
        "members": ["bob@example.com", "charlie@example.com"],
        "labels": [
            {"name": "Frontend", "color": "#1E88E5"},
            {"name": "Backend", "color": "#43A047"},
            {"name": "Bug", "color": "#E53935"},
            {"name": "Design", "color": "#FB8C00"},
        ],
        "tasks": [
            {
                "title": "Build landing page hero section",
                "description": "Create the hero banner with CTA and imagery",
                "status": "done",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=-3)).date().isoformat(),
                "labels": ["Frontend", "Design"],
                "subtasks": [
                    {
                        "title": "Create hero illustration",
                        "description": "Commission the hero artwork",
                        "status": "done",
                        "priority": "medium",
                        "assignee": "charlie@example.com",
                        "labels": ["Design"],
                    }
                ],
            },
            {
                "title": "Implement authentication flow",
                "description": "Wire up login and registration screens",
                "status": "in_progress",
                "priority": "urgent",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=5)).date().isoformat(),
                "labels": ["Frontend", "Backend"],
                "subtasks": [],
            },
            {
                "title": "Fix contact form 500 error",
                "description": "Contact form returns a server error on submit",
                "status": "todo",
                "priority": "high",
                "assignee": "charlie@example.com",
                "due_date": (datetime.now() + timedelta(days=2)).date().isoformat(),
                "labels": ["Bug", "Backend"],
                "subtasks": [],
            },
            {
                "title": "Improve SEO meta tags",
                "description": "Add proper title, description and Open Graph tags",
                "status": "done",
                "priority": "medium",
                "assignee": "charlie@example.com",
                "due_date": (datetime.now() + timedelta(days=-1)).date().isoformat(),
                "labels": ["Frontend", "Backend"],
                "subtasks": [],
            },
            {
                "title": "Create pricing page",
                "description": "Build the pricing page with tier comparison table",
                "status": "in_progress",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=6)).date().isoformat(),
                "labels": ["Frontend", "Design"],
                "subtasks": [
                    {
                        "title": "Design pricing tier cards",
                        "description": "Craft the visual components for each tier",
                        "status": "done",
                        "priority": "medium",
                        "assignee": "charlie@example.com",
                        "labels": ["Design"],
                    }
                ],
            },
            {
                "title": "Set up analytics tracking",
                "description": "Install GA4 and configure conversion events",
                "status": "todo",
                "priority": "low",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=9)).date().isoformat(),
                "labels": ["Backend"],
                "subtasks": [],
            },
            {
                "title": "Migrate CMS content",
                "description": "Move blog posts from the old CMS to the new one",
                "status": "in_progress",
                "priority": "high",
                "assignee": "charlie@example.com",
                "due_date": (datetime.now() + timedelta(days=4)).date().isoformat(),
                "labels": ["Backend"],
                "subtasks": [],
            },
            {
                "title": "Write user documentation",
                "description": "Document the redesigned site features",
                "status": "todo",
                "priority": "medium",
                "assignee": None,
                "due_date": (datetime.now() + timedelta(days=12)).date().isoformat(),
                "labels": ["Design"],
                "subtasks": [],
            },
            {
                "title": "Run accessibility audit",
                "description": "WCAG 2.1 audit across all key pages",
                "status": "todo",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=3)).date().isoformat(),
                "labels": ["Frontend", "Bug"],
                "subtasks": [],
            },
            {
                "title": "Optimize site performance",
                "description": "Improve LCP and reduce bundle size",
                "status": "in_progress",
                "priority": "medium",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=8)).date().isoformat(),
                "labels": ["Frontend", "Backend"],
                "subtasks": [
                    {
                        "title": "Lazy load images",
                        "description": "Add loading=lazy to all images below the fold",
                        "status": "done",
                        "priority": "medium",
                        "assignee": "bob@example.com",
                        "labels": ["Frontend"],
                    }
                ],
            },
            {
                "title": "Add 404 page",
                "description": "Create a branded 404 page with helpful links",
                "status": "todo",
                "priority": "low",
                "assignee": None,
                "due_date": (datetime.now() + timedelta(days=15)).date().isoformat(),
                "labels": ["Frontend", "Design"],
                "subtasks": [],
            },
        ],
    },
    {
        "name": "Mobile App",
        "description": "Native mobile app for iOS and Android",
        "owner": "alice@example.com",
        "members": ["bob@example.com"],
        "labels": [
            {"name": "iOS", "color": "#3949AB"},
            {"name": "Android", "color": "#7CB342"},
            {"name": "Backend", "color": "#43A047"},
        ],
        "tasks": [
            {
                "title": "Set up push notification service",
                "description": "Integrate FCM and APNs providers",
                "status": "in_progress",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=7)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [
                    {
                        "title": "Configure APNs certificates",
                        "description": "Upload and wire up the APNs auth key",
                        "status": "done",
                        "priority": "high",
                        "assignee": "bob@example.com",
                        "labels": ["iOS"],
                    },
                    {
                        "title": "Configure FCM project",
                        "description": "Create the Firebase project and service account",
                        "status": "todo",
                        "priority": "medium",
                        "assignee": "bob@example.com",
                        "labels": ["Android"],
                    },
                ],
            },
            {
                "title": "Design onboarding screens",
                "description": "Produce the 4-step onboarding flow design",
                "status": "todo",
                "priority": "medium",
                "assignee": None,
                "due_date": (datetime.now() + timedelta(days=10)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [],
            },
            {
                "title": "Implement dark mode",
                "description": "Add system-aware dark theme across the app",
                "status": "in_progress",
                "priority": "medium",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=6)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [],
            },
            {
                "title": "Add biometric login",
                "description": "Support Face ID and fingerprint authentication",
                "status": "todo",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=8)).date().isoformat(),
                "labels": ["iOS", "Android", "Backend"],
                "subtasks": [
                    {
                        "title": "Integrate biometric SDK",
                        "description": "Wire up native biometric APIs",
                        "status": "todo",
                        "priority": "high",
                        "assignee": "bob@example.com",
                        "labels": ["iOS", "Android"],
                    }
                ],
            },
            {
                "title": "Localize app for Spanish",
                "description": "Add es locale and translate all UI strings",
                "status": "todo",
                "priority": "low",
                "assignee": None,
                "due_date": (datetime.now() + timedelta(days=20)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [],
            },
            {
                "title": "Integrate crash reporting",
                "description": "Add Sentry for iOS and Android",
                "status": "done",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=-2)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [],
            },
            {
                "title": "Fix offline cache bug",
                "description": "Cached data goes stale when network returns",
                "status": "todo",
                "priority": "urgent",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=1)).date().isoformat(),
                "labels": ["Android", "Backend"],
                "subtasks": [
                    {
                        "title": "Reproduce stale cache scenario",
                        "description": "Write a reliable reproducer",
                        "status": "todo",
                        "priority": "high",
                        "assignee": "bob@example.com",
                        "labels": ["Android"],
                    }
                ],
            },
            {
                "title": "Set up CI/CD pipeline",
                "description": "Automate builds and TestFlight/Firebase App Distribution",
                "status": "in_progress",
                "priority": "medium",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=5)).date().isoformat(),
                "labels": ["Backend"],
                "subtasks": [],
            },
            {
                "title": "App store listing",
                "description": "Prepare screenshots and App Store description",
                "status": "todo",
                "priority": "low",
                "assignee": None,
                "due_date": (datetime.now() + timedelta(days=14)).date().isoformat(),
                "labels": ["iOS", "Android"],
                "subtasks": [],
            },
            {
                "title": "Migrate to modular architecture",
                "description": "Split monolith feature code into modules",
                "status": "in_progress",
                "priority": "high",
                "assignee": "bob@example.com",
                "due_date": (datetime.now() + timedelta(days=11)).date().isoformat(),
                "labels": ["Backend"],
                "subtasks": [],
            },
        ],
    },
]


class Client:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.http = httpx.Client(base_url=self.base_url, timeout=TIMEOUT)
        self.tokens = {}
        self.user_ids = {}

    def request(self, method, path, **kwargs):
        response = self.http.request(method, path, **kwargs)
        print(f"{method.upper():6} {path:55} -> {response.status_code}")
        if response.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"{method} {path} -> {response.status_code}: {response.text}",
                request=response.request,
                response=response,
            )
        return response.json()

    def register_or_login(self, user):
        register = self.http.post(
            "/auth/register",
            json={"name": user["name"], "email": user["email"], "password": user["password"]},
        )
        if register.status_code == 201:
            token = register.json()["token"]["access_token"]
            user_id = register.json()["user"]["id"]
            print(f"REGISTERED {user['email']}")
        else:
            login = self.http.post(
                "/auth/login",
                data={"username": user["email"], "password": user["password"]},
            )
            if login.status_code != 200:
                raise SystemExit(
                    f"Could not register or login {user['email']}: {register.status_code} {register.text}"
                )
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            user_id = self.request("GET", "/auth/me", headers=headers)["id"]
            print(f"LOGGED IN {user['email']}")
        self.tokens[user["email"]] = token
        self.user_ids[user["email"]] = user_id

    def headers(self, email):
        return {"Authorization": f"Bearer {self.tokens[email]}"}

    def get_or_create_project(self, project_def):
        owner_email = project_def["owner"]
        response = self.http.get("/projects", headers=self.headers(owner_email))
        response.raise_for_status()
        existing = next(
            (p for p in response.json() if p["name"] == project_def["name"]), None
        )
        if existing:
            print(f"REUSING  project '{project_def['name']}' id={existing['id']}")
            return existing
        return self.request(
            "POST",
            "/projects",
            headers=self.headers(owner_email),
            json={
                "name": project_def["name"],
                "description": project_def.get("description"),
            },
        )

    def invite_member(self, project, member_email):
        owner_email = project["created_by_email"]
        invitation = self.request(
            "POST",
            f"/projects/{project['id']}/invitations",
            headers=self.headers(owner_email),
            json={"email": member_email},
        )
        token = invitation["token"]
        # Member logs in and accepts the invitation
        self.request(
            "POST",
            f"/invitations/{token}/accept",
            headers=self.headers(member_email),
        )

    def ensure_members(self, project, members):
        for member_email in members:
            member_ids = {m["user_id"] for m in self.request(
                "GET",
                f"/projects/{project['id']}/members",
                headers=self.headers(project["created_by_email"]),
            )}
            if self.user_ids[member_email] not in member_ids:
                self.invite_member(project, member_email)

    def create_labels(self, project, labels):
        existing = {
            label["name"]: label["id"]
            for label in self.request(
                "GET",
                f"/projects/{project['id']}/labels",
                headers=self.headers(project["created_by_email"]),
            )
        }
        label_ids = {}
        for label in labels:
            if label["name"] in existing:
                label_ids[label["name"]] = existing[label["name"]]
                continue
            response = self.request(
                "POST",
                f"/projects/{project['id']}/labels",
                headers=self.headers(project["created_by_email"]),
                json=label,
            )
            label_ids[label["name"]] = response["id"]
        return label_ids

    def get_existing_tasks(self, project, parent_id=None):
        params = {}
        if parent_id is not None:
            params = {"parent_id": parent_id}
        response = self.http.get(
            f"/projects/{project['id']}/tasks",
            headers=self.headers(project["created_by_email"]),
            params=params,
        )
        response.raise_for_status()
        return {task["title"]: task for task in response.json()}

    def create_task(self, project, task_def, parent_id=None):
        existing = self.get_existing_tasks(project, parent_id)
        if task_def["title"] in existing:
            return existing[task_def["title"]]
        payload = {
            "title": task_def["title"],
            "description": task_def.get("description"),
            "status": task_def.get("status", "todo"),
            "priority": task_def.get("priority", "medium"),
            "due_date": task_def.get("due_date"),
            "assignee_id": self.user_ids.get(task_def.get("assignee")),
            "parent_id": parent_id,
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        try:
            return self.request(
                "POST",
                f"/projects/{project['id']}/tasks",
                headers=self.headers(project["created_by_email"]),
                json=payload,
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 400 and "subtask" in exc.response.text.lower():
                print(f"  SKIPPING task '{task_def['title']}' (parent is done)")
                return None
            raise

    def attach_label(self, task_id, label_id, email):
        self.request(
            "POST",
            f"/tasks/{task_id}/labels/{label_id}",
            headers=self.headers(email),
        )

    def seed_project(self, project_def):
        owner_email = project_def["owner"]
        project = self.get_or_create_project(project_def)
        project["created_by_email"] = owner_email

        self.ensure_members(project, project_def.get("members", []))

        label_ids = self.create_labels(project, project_def.get("labels", []))

        for task_def in project_def.get("tasks", []):
            task = self.create_task(project, task_def)
            for label_name in task_def.get("labels", []):
                self.attach_label(task["id"], label_ids[label_name], owner_email)
            for subtask_def in task_def.get("subtasks", []):
                subtask = self.create_task(project, subtask_def, parent_id=task["id"])
                if not subtask:
                    continue
                for label_name in subtask_def.get("labels", []):
                    self.attach_label(subtask["id"], label_ids[label_name], owner_email)

    def run(self):
        for user in USERS:
            self.register_or_login(user)

        print("\n" + "=" * 70)
        print("SEEDING PROJECTS")
        print("=" * 70)
        for project_def in PROJECTS:
            self.seed_project(project_def)

        print("\n" + "=" * 70)
        print("DONE. Credentials:")
        print("=" * 70)
        for user in USERS:
            print(f"  name:     {user['name']}")
            print(f"  email:    {user['email']}")
            print(f"  password: {user['password']}")
            print()


if __name__ == "__main__":
    try:
        Client(BASE_URL).run()
    except httpx.ConnectError as exc:
        print(
            f"Could not connect to {BASE_URL}. "
            "Start the server first: `uvicorn main:app --reload` inside the server dir.",
            file=sys.stderr,
        )
        sys.exit(1)
