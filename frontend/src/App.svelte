<script lang="ts">
  import Flash from "./lib/Flash.svelte";
  import Footer from "./lib/Footer.svelte";
  import Navigation from "./lib/Navigation.svelte";
  import { namePage } from "./lib/page";
  import PasskeyOffer from "./lib/PasskeyOffer.svelte";
  import { onMount } from "svelte";
  import { Api, ApiError, type InvitationOut } from "./lib/api";
  import { provideApp } from "./lib/context";
  import { errorMessage } from "./lib/errors";
  import { chooseLanguage, chosenLanguage } from "./lib/language";
  import type { Locale } from "./paraglide/runtime.js";
  import { followHistory, interceptLinks, match, navigate, route } from "./lib/router.svelte";
  import { AppState } from "./lib/state.svelte";
  import { m } from "./paraglide/messages.js";
  import Account from "./pages/Account.svelte";
  import Activity from "./pages/Activity.svelte";
  import Admin from "./pages/Admin.svelte";
  import Balances from "./pages/Balances.svelte";
  import BillForm from "./pages/BillForm.svelte";
  import Bills from "./pages/Bills.svelte";
  import Login from "./pages/Login.svelte";
  import Reconciliations from "./pages/Reconciliations.svelte";
  import Reports from "./pages/Reports.svelte";
  import Documents from "./pages/Documents.svelte";
  import Services from "./pages/Services.svelte";
  import Settlements from "./pages/Settlements.svelte";
  import Setup from "./pages/Setup.svelte";
  import Welcome from "./pages/Welcome.svelte";

  let { api = new Api(), reload = () => location.reload() }: { api?: Api; reload?: () => void } = $props();

  // One API for the app's lifetime: the state is built from it once.
  // svelte-ignore state_referenced_locally
  const app = new AppState(api);
  provideApp(app);

  /** What the app is showing before anyone is logged in. */
  let stage = $state<"loading" | "setup" | "login" | "welcome" | "invalid-link" | "ready" | "error">("loading");
  let problem = $state("");
  let root: HTMLElement;

  /** The link being followed, and whom it is for, while its page is shown. */
  let invitation = $state<{ token: string; owner: InvitationOut } | null>(null);

  /**
   * Show the page an invitation or reset link opens, at /welcome with the token in the fragment,
   * or say the link no longer works.
   */
  async function welcome(): Promise<void> {
    const token = decodeURIComponent(location.hash.slice(1));
    try {
      if (!token) throw new Error("no token");
      invitation = { token, owner: await api.readInvitation(token) };
      stage = "welcome";
    } catch {
      stage = "invalid-link";
    }
  }

  /** Leave a link's page for the app itself, dropping the token from the address and history. */
  function leaveLink(): void {
    invitation = null;
    navigate("/", { replace: true });
  }

  async function start(): Promise<void> {
    try {
      const site = await api.setupState();
      app.title = site.title;
      namePage(app.appName);
      if (route.path === "/welcome") return await welcome();
      if (site.required) {
        stage = "setup";
        return;
      }
      app.me = await api.me();
      if (followAccountLanguage()) return;
      await app.refresh();
      stage = "ready";
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) stage = "login";
      else {
        problem = errorMessage(error);
        stage = "error";
      }
    }
  }

  /**
   * Switch to the language saved on the account when this browser shows another, so a choice
   * made on one device follows the person to every other. Returns whether a reload is under way.
   */
  function followAccountLanguage(): boolean {
    const wanted = app.me?.language;
    if (!wanted || wanted === chosenLanguage()) return false;
    let reloading = false;
    chooseLanguage(wanted as Locale, () => {
      reloading = true;
      reload();
    });
    return reloading;
  }

  async function loggedIn(): Promise<void> {
    if (followAccountLanguage()) return;
    await app.refresh();
    stage = "ready";
  }

  async function logOut(): Promise<void> {
    await api.logOut();
    app.me = null;
    stage = "login";
    navigate("/", { replace: true });
  }

  onMount(() => {
    const stopHistory = followHistory();
    const stopLinks = interceptLinks(root);
    start();
    return () => {
      stopHistory();
      stopLinks();
    };
  });

  const billId = $derived(match("/bills/:id", route.path)?.id);
</script>

<div class="app" bind:this={root}>
  {#if stage === "loading"}
    <p class="centre">{m.loading()}</p>
  {:else if stage === "error"}
    <p class="centre" role="alert">{problem}</p>
  {:else if stage === "setup"}
    <Setup onDone={loggedIn} />
  {:else if stage === "login"}
    <Login onDone={loggedIn} />
  {:else if stage === "welcome" && invitation}
    <Welcome
      token={invitation.token}
      invitation={invitation.owner}
      onDone={() => {
        leaveLink();
        loggedIn();
      }}
    />
  {:else if stage === "invalid-link"}
    <div class="card narrow">
      <p role="alert">{m.invitation_invalid()}</p>
      <button
        type="button"
        onclick={() => {
          leaveLink();
          stage = "loading";
          start();
        }}>{m.go_to_login()}</button
      >
    </div>
  {:else}
    <Navigation onLogOut={logOut} />
    <main>
      <PasskeyOffer />
      <Flash />
      {#if route.path === "/"}
        <Balances />
      {:else if route.path === "/bills"}
        <Bills />
      {:else if route.path === "/bills/new"}
        <BillForm />
      {:else if billId}
        {#key billId}
          <BillForm id={Number(billId)} />
        {/key}
      {:else if route.path === "/settlements"}
        <Settlements />
      {:else if route.path === "/reports"}
        <Reports />
      {:else if route.path === "/services"}
        <Services />
      {:else if route.path === "/documents"}
        <Documents />
      {:else if route.path === "/activity"}
        <Activity />
      {:else if route.path === "/account"}
        <Account />
      {:else if route.path === "/admin" && app.isAdmin}
        <Admin />
      {:else if route.path === "/reconciliation" && app.me?.reconciliation_enabled}
        <Reconciliations />
      {:else}
        <p>{m.not_found()}</p>
      {/if}
    </main>
  {/if}
  {#if stage !== "loading"}<Footer />{/if}
</div>
