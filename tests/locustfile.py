import uuid
from locust import HttpUser, task, between

class WasteEyeUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Simulate user signup and login to acquire session cookies before testing."""
        self.username = f"user_{uuid.uuid4().hex[:6]}"
        self.email = f"{self.username}@test.com"
        self.password = "password123"
        
        # 1. Sign up
        self.client.post("/signup", data={
            "name": self.username,
            "email": self.email,
            "password": self.password,
            "password2": self.password
        })
        
        # 2. Log in
        self.client.post("/login", data={
            "email": self.email,
            "password": self.password
        })

    @task(3)
    def view_dashboard(self):
        self.client.get("/")

    @task(2)
    def view_scan_page(self):
        self.client.get("/scan")

    @task(2)
    def view_history(self):
        self.client.get("/history")

    @task(2)
    def view_marketplace(self):
        self.client.get("/marketplace")

    @task(1)
    def view_centers(self):
        self.client.get("/recycling-centers")

    @task(1)
    def view_profile(self):
        self.client.get("/profile")
