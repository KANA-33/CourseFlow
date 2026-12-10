# Account authentication

## APIs

- `POST /api/v1/auth/register`: display name, email, password and confirmation.
  Creates an unlinked user and logs them in using the same cookie/bearer contract.
  Duplicate normalized emails return 409; validation errors return 422 without
  echoing passwords. Separate registration counters allow 5 attempts per email
  and 10 per IP per fixed 15-minute window.

- `POST /api/v1/auth/login`: email and password. Web gets an HttpOnly,
  SameSite=Strict, Secure cookie with no token in the response body. Native
  requests include `session_type: "bearer"` and receive an opaque access token.
- `POST /api/v1/auth/logout`: revoke the current session and clear the cookie.
- `GET /api/v1/me`: current user's ID, name and email.
- `GET /api/v1/auth/session`: current user and session expiration time.

Passwords use salted scrypt (N=131072, r=8, p=1). Database sessions store token
hashes and last one hour by default (`AUTH_SESSION_SECONDS`, 60–86400). Logout,
password reset, disabled accounts and expiration invalidate sessions server-side.
Each browser login rotates its previous session. Database counters allow 10
login attempts per email and 30 per IP per fixed 15-minute window. Invalid login
responses do not disclose whether an email exists; validation never echoes passwords.
The frontend clears native tokens and returns to sign-in on authenticated 401s.
Each new web page load or refresh starts at the sign-in form. The frontend does
not restore access from an existing session cookie; successful login is required
before it mounts the workspace and requests course data.

## First account

The login page offers **Create an account** with name, email, password and
confirmation fields. Registration requires 12–128 character matching passwords.
Success logs in automatically; new users initially have no Canvas data. A public
registration never claims an existing Canvas user by matching email. Email
verification and forgotten-password delivery are not implemented in this scope.
Existing demo users should use the trusted local binding command below to keep
their courses and history; registering a new account does not transfer those records.

From the repository root:

```sh
source .venv/bin/activate
python -m alembic upgrade head
python -m scripts.create_account --user-id 1 --enable-local-web
```

Replace `1` with the existing demo student's `DEVELOPMENT_USER_ID` if different.
Binding that existing user preserves courses, grades and AI learning history.
The command uses the existing email or prompts for one, then asks twice for a
12–128 character CourseFlow password without echoing it. Do not put passwords
in chat, source files or command-line arguments. This is a CourseFlow password.

The explicit `--enable-local-web` flag updates ignored backend `.env` and
frontend `.env.local` settings. Restart API and Expo afterwards. It enables
`ACCOUNT_AUTH_ENABLED`, `AUTH_ALLOW_LOOPBACK_HTTP`, `EXPO_PUBLIC_ACCOUNT_AUTH`
and `EXPO_PUBLIC_ALLOW_LOCAL_AUTH`, and adds localhost web origins to CORS.
To enable the local login/registration UI without provisioning an admin account,
run `python -c "from scripts.create_account import enable_local_web; enable_local_web()"`.
HTTP is allowed only in development with both a loopback peer and hostname.
Phone account login and hosted deployments require HTTPS; use same-site frontend
and API domains for strict cookies. Production refuses HTTP regardless of flags.

New accounts can be provisioned with `--email ... --name ...` without `--user-id`.
They have no access to the existing demo student's data. Password reset uses
`--user-id N --reset`, invalidating all that account's sessions. Public registration
uses the web form; email-based password reset remains outside this scope.

## Compatibility and limits

Account mode disables legacy local browser bootstrap, automatic LAN sessions
and the shared development token as ways to bypass login. Disabling account mode
preserves the existing single-account demo. Current users are resolved from the
session, never a request-supplied user ID.

The read-only `GET /api/v1/canvas/connection` bridge recognizes only the existing
configured Canvas user. Its OAuth authorize/disconnect capabilities are false.
Other users see that no Canvas account is linked. Canvas reads still validate
token ownership; a configured connection status does not guarantee token validity.
Canvas OAuth callbacks, per-user Canvas tokens, email
verification and forgotten-password delivery remain separate work. Email alone
never links a login to another student's Canvas identity.

Migration `0004_account_auth` adds account credential, session and rate-limit
tables without modifying course records. Tests use SQLite and a separately
migrated disposable PostgreSQL database (`COURSEFLOW_TEST_DATABASE_URL`), never
the real Canvas database. They cover cookie/bearer login, logout revocation,
expiry, CSRF, secure transport, throttling, password hashing and user isolation.

## Nonblocking demo connection

Registration and login open the workspace immediately. Profile's **Connect Canvas**
button checks the existing configuration; it does not start OAuth. Unlinked users
can navigate the app with empty course/study views and no automatic Canvas sync.

For a trusted local demo account that has no learning records, an administrator
can attach its login and existing sessions to the configured Canvas identity:

```sh
.venv/bin/python -m scripts.link_demo_account --from-user <unlinked-user-id>
```

The helper refuses populated source accounts or an occupied target login. Public
registration never performs this binding automatically. It preserves the password,
session tokens and existing Canvas records.
