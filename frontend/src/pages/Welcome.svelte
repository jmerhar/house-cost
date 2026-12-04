<script lang="ts">
  // The page an invitation or reset link opens: the person chooses their password and is logged
  // in, then offered a passkey on a device that has a fingerprint, face or screen-lock reader.
  import { WelcomeForm } from "@jmerhar/jigkit/auth/svelte";
  import type { InvitationOut } from "../lib/api";
  import { useApp } from "../lib/context";
  import { errorMessage } from "../lib/errors";
  import { memory } from "../lib/passkeys";
  import { m } from "../paraglide/messages.js";

  let { token, invitation, onDone }: { token: string; invitation: InvitationOut; onDone: () => void } = $props();
  const app = useApp();

  async function accept(password: string): Promise<void> {
    app.me = await app.api.acceptInvitation(token, password);
    app.offerPasskey =
      app.authenticator.supported() && !memory.offerDeclined() && (await app.authenticator.builtIn().catch(() => false));
  }
</script>

<WelcomeForm
  labels={{
    heading: invitation.reset ? m.reset_title() : m.welcome_title(),
    intro: invitation.reset ? m.reset_intro({ name: invitation.name }) : m.welcome_intro({ name: invitation.name }),
    login: m.field_login(),
    password: m.field_password(),
    passwordHint: m.field_password_hint(),
    repeat: m.field_password_repeat(),
    mismatch: m.passwords_differ(),
    submit: m.welcome_submit(),
    submitting: m.saving(),
  }}
  login={invitation.login}
  {accept}
  {errorMessage}
  {onDone}
/>
