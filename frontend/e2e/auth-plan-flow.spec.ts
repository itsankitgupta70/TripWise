import { expect, test } from "@playwright/test";

const user = {
  id: "plan-flow-user",
  email: "traveler@example.com",
  full_name: "TripWise Traveler",
  role: "user",
  is_active: true,
};
const admin = { ...user, id: "admin-user", email: "admin@example.com", role: "admin" };

test("Plan a Trip CTA sends anonymous visitors to sign-in", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        authenticated: false,
        user: null,
        is_guest: false,
        guest_id: null,
      },
    })
  );

  await page.goto("/");
  await page.getByRole("link", { name: "Plan a Trip" }).first().click();

  await expect(page).toHaveURL(/\/login\?next=/);
});

test("legacy plan route preserves its destination through sign-in", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        authenticated: false,
        user: null,
        is_guest: false,
        guest_id: null,
      },
    })
  );

  await page.goto("/plan?destination=udaipur-rajasthan");
  await expect(page).toHaveURL(/\/login\?next=/);
  expect(new URL(page.url()).searchParams.get("next")).toBe(
    "/trips/new?destination=udaipur-rajasthan"
  );
});

test("sign-in returns an unauthenticated plan request to the trip wizard", async ({
  page,
}) => {
  let signedIn = false;
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        authenticated: signedIn,
        user: signedIn ? user : null,
        is_guest: false,
        guest_id: null,
      },
    })
  );
  await page.route("**/api/v1/auth/login", async (route) => {
    signedIn = true;
    await route.fulfill({ json: { user, message: "Login successful" } });
  });

  await page.goto("/trips/new?destination=udaipur-rajasthan");
  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password").fill("StrongPassword123!");
  await page.getByRole("button", { name: /Sign In/ }).click();

  await expect(
    page.getByRole("heading", { name: "Plan a new journey" })
  ).toBeVisible();
  await expect(page).toHaveURL(/\/trips\/new\?destination=udaipur-rajasthan$/);
});

test("guest mode returns an unauthenticated plan request to the trip wizard", async ({
  page,
}) => {
  let guestSessionCreated = false;
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        authenticated: false,
        user: null,
        is_guest: guestSessionCreated,
        guest_id: guestSessionCreated ? "guest-plan-flow" : null,
      },
    })
  );
  await page.route("**/api/v1/guest/session", async (route) => {
    guestSessionCreated = true;
    await route.fulfill({
      status: 201,
      json: { guest_id: "guest-plan-flow", message: "Guest session created" },
    });
  });

  await page.goto("/trips/new");
  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByRole("button", { name: "Continue as Guest" }).click();

  await expect(
    page.getByRole("heading", { name: "Plan a new journey" })
  ).toBeVisible();
  await expect(page).toHaveURL(/\/trips\/new$/);
});

test("sign-in ignores an external return URL", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: {
        authenticated: true,
        user,
        is_guest: false,
        guest_id: null,
      },
    })
  );
  await page.route("**/api/v1/auth/login", (route) =>
    route.fulfill({ json: { user, message: "Login successful" } })
  );
  await page.route("**/api/v1/trips", (route) => route.fulfill({ json: [] }));

  await page.goto("/login?next=https%3A%2F%2Fexample.com");
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password").fill("StrongPassword123!");
  await page.getByRole("button", { name: /Sign In/ }).click();

  await expect(page).toHaveURL(/\/dashboard$/);
});

test("Settings is hidden from regular users and guests and redirects direct access", async ({
  page,
}) => {
  let authStatus: {
    authenticated: boolean;
    user: typeof user | null;
    is_guest: boolean;
    guest_id: string | null;
  } = {
    authenticated: true,
    user,
    is_guest: false,
    guest_id: null,
  };
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: authStatus }));
  await page.route("**/api/v1/trips**", (route) => route.fulfill({ json: [] }));

  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: "Settings" })).toHaveCount(0);
  await page.goto("/settings");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("link", { name: "Settings" })).toHaveCount(0);

  authStatus = {
    authenticated: false,
    user: null,
    is_guest: true,
    guest_id: "guest-session",
  };
  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: "Settings" })).toHaveCount(0);
});

test("admin can promote an existing user from Settings with a CSRF token", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: { authenticated: true, user: admin, is_guest: false, guest_id: null },
    })
  );
  await page.route("**/api/v1/providers/status", (route) =>
    route.fulfill({
      json: { priority_order: [], state_scope: "test", providers: [], activity_log: [] },
    })
  );
  await page.route("**/api/v1/auth/csrf", (route) =>
    route.fulfill({ json: { csrf_token: "test-csrf-token", expires_at: "2027-01-01T00:00:00Z" } })
  );
  await page.route("**/api/v1/admin/users/promote", async (route) => {
    expect(route.request().headers()["x-csrf-token"]).toBe("test-csrf-token");
    expect(route.request().postDataJSON()).toEqual({ email: "promoted@example.com" });
    await route.fulfill({
      json: {
        email: "promoted@example.com",
        role: "admin",
        message: "User promoted to administrator.",
      },
    });
  });
  await page.route("**/api/v1/admin/users/demote", async (route) => {
    expect(route.request().headers()["x-csrf-token"]).toBe("test-csrf-token");
    expect(route.request().postDataJSON()).toEqual({ email: "promoted@example.com" });
    await route.fulfill({
      json: {
        email: "promoted@example.com",
        role: "user",
        message: "User demoted to standard user.",
      },
    });
  });

  await page.goto("/settings");
  await expect(page.getByRole("link", { name: "Settings" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "User Administration" })).toBeVisible();
  await page.getByLabel("Account email").fill("promoted@example.com");
  await page.getByRole("button", { name: "Promote to admin" }).click();
  await expect(page.getByText("User promoted to administrator.")).toBeVisible();

  await page.getByLabel("Account email").fill("promoted@example.com");
  page.once("dialog", async (dialog) => {
    expect(dialog.message()).toContain("last active administrator cannot be demoted");
    await dialog.accept();
  });
  await page.getByRole("button", { name: "Demote to user" }).click();
  await expect(page.getByText("User demoted to standard user.")).toBeVisible();
});
