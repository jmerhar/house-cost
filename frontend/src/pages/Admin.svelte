<script lang="ts">
  import { namePage } from "../lib/page";
  import ArrowUp from "@lucide/svelte/icons/arrow-up";
  import CircleOff from "@lucide/svelte/icons/circle-off";
  import Check from "@lucide/svelte/icons/check";
  import Copy from "@lucide/svelte/icons/copy";
  import KeyRound from "@lucide/svelte/icons/key-round";
  import Landmark from "@lucide/svelte/icons/landmark";
  import Link from "@lucide/svelte/icons/link";
  import Pencil from "@lucide/svelte/icons/pencil";
  import Percent from "@lucide/svelte/icons/percent";
  import Plus from "@lucide/svelte/icons/plus";
  import RotateCcw from "@lucide/svelte/icons/rotate-ccw";
  import Trash2 from "@lucide/svelte/icons/trash-2";
  import { CopyButton } from "@jmerhar/jigkit/clipboard/svelte";
  import { onMount } from "svelte";
  import type { Category, Household, Person, Rule } from "../lib/api";
  import BankAccountForm from "../lib/BankAccountForm.svelte";
  import { useApp } from "../lib/context";
  import { errorMessage } from "../lib/errors";
  import { day, iban, moment, parsePercent, percent, today } from "../lib/format";
  import { LANGUAGE_NAMES } from "../lib/language";
  import { m } from "../paraglide/messages.js";
  import { locales, type Locale } from "../paraglide/runtime.js";

  const app = useApp();
  let people = $state<Person[]>([]);
  let rules = $state<Rule[]>([]);
  let reconciliation = $state(app.me?.reconciliation_enabled ?? false);
  let error = $state("");

  async function load(): Promise<void> {
    try {
      [people, rules] = await Promise.all([app.api.people(), app.api.rules()]);
      await app.refresh();
    } catch (failure) {
      error = errorMessage(failure);
    }
  }

  onMount(() => {
    load();
  });

  /** Run a change, then reload what it may have changed; any refusal is shown. */
  async function attempt(change: () => Promise<unknown>): Promise<boolean> {
    error = "";
    try {
      await change();
      await load();
      return true;
    } catch (failure) {
      error = errorMessage(failure);
      return false;
    }
  }

  // --- Households ---
  let householdName = $state("");
  /** The household whose bank account form is open, if any. */
  let bankFor = $state<number | null>(null);
  async function addHousehold(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    const position = Math.max(-1, ...app.households.map((h) => h.position)) + 1;
    if (await attempt(() => app.api.createHousehold({ name: householdName, position, active: true }))) householdName = "";
  }
  function saveHousehold(household: Household, changes: Partial<Household>): Promise<boolean> {
    return attempt(() =>
      app.api.updateHousehold(household.id, {
        name: household.name,
        position: household.position,
        active: household.active,
        ...changes,
      }),
    );
  }
  function toggleHousehold(household: Household): void {
    if (household.active && !confirm(m.confirm_deactivate_household({ name: household.name }))) return;
    saveHousehold(household, { active: !household.active });
  }
  function renameHousehold(household: Household): void {
    const name = prompt(m.field_name(), household.name);
    if (name && name !== household.name) saveHousehold(household, { name });
  }

  // --- People ---
  let personForm = $state<{
    id: number | null;
    name: string;
    login: string;
    role: "admin" | "member";
    language: string;
    householdId: string;
    active: boolean;
    password: string;
    email: string;
    phone: string;
  } | null>(null);
  const channels = $derived(app.me?.notify_channels ?? []);
  function newPerson(): void {
    personForm = {
      id: null,
      name: "",
      login: "",
      role: "member",
      language: "",
      householdId: String(app.households[0]?.id ?? ""),
      active: true,
      password: "",
      email: "",
      phone: "",
    };
  }
  function editPerson(person: Person): void {
    personForm = {
      id: person.id,
      name: person.name,
      login: person.login,
      role: person.role,
      language: person.language ?? "",
      householdId: String(person.household_id),
      active: person.active,
      password: "",
      email: person.email ?? "",
      phone: person.phone ?? "",
    };
  }
  async function savePerson(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    const form = personForm;
    if (!form) return;
    const fields = {
      name: form.name,
      login: form.login,
      role: form.role,
      language: (form.language || null) as Locale | null,
      household_id: Number(form.householdId),
      email: form.email,
      phone: form.phone,
    };
    const ok = await attempt(async () => {
      if (form.id !== null) {
        await app.api.updatePerson(form.id, { ...fields, active: form.active, password: form.password || null });
        return;
      }
      const made = await app.api.createPerson({ ...fields, password: form.password || null });
      if (!form.password) await makeLink(made);
    });
    if (ok) personForm = null;
  }

  /** The link just made, for the admin to send: whom it is for, its address, when it runs out. */
  let link = $state<{ id: number; name: string; url: string; expires: string; reset: boolean } | null>(null);

  /**
   * The address a link's token opens. The token travels in the fragment, which the browser never
   * sends with the page; the welcome page then sends it in a request body, never a path, so no
   * access log records it.
   */
  const linkFor = (token: string) => `${location.origin}/welcome#${encodeURIComponent(token)}`;

  async function makeLink(person: Person): Promise<void> {
    const made = await app.api.invite(person.id);
    link = { id: person.id, name: person.name, url: linkFor(made.token), expires: made.expires_at, reset: person.has_password === true };
  }
  function sendLink(person: Person): void {
    attempt(() => makeLink(person));
  }
  function cancelLink(person: Person): void {
    if (link?.id === person.id) link = null;
    attempt(() => app.api.uninvite(person.id));
  }

  // --- Categories and rules ---
  let categoryName = $state("");
  async function addCategory(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (await attempt(() => app.api.createCategory({ name: categoryName, description: "", active: true }))) categoryName = "";
  }
  function toggleCategory(category: Category): void {
    if (category.active && !confirm(m.confirm_deactivate_category({ name: category.name }))) return;
    attempt(() =>
      app.api.updateCategory(category.id, { name: category.name, description: category.description, active: !category.active }),
    );
  }

  let ruleFor = $state<number | null>(null);
  let ruleFrom = $state(today());
  let ruleNote = $state("");
  let ruleShares = $state<Record<number, string>>({});
  function newRule(category: Category): void {
    ruleFor = category.id;
    ruleFrom = today();
    ruleNote = "";
    // Start from the category's current split, which a change usually adjusts.
    const latest = rules.filter((rule) => rule.category_id === category.id).at(-1);
    ruleShares = Object.fromEntries(
      app.households.map((h) => [h.id, String((latest?.shares.find((s) => s.household_id === h.id)?.basis_points ?? 0) / 100)]),
    );
  }
  const ruleTotal = $derived(Object.values(ruleShares).reduce((sum, text) => sum + (parsePercent(text) ?? 0), 0));
  async function saveRule(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (ruleFor === null) return;
    const shares = app.households.map((h) => ({ household_id: h.id, basis_points: parsePercent(ruleShares[h.id] ?? "0") }));
    if (shares.some((s) => s.basis_points === null) || ruleTotal !== 10_000) {
      error = m.error_shares_total();
      return;
    }
    const category = ruleFor;
    const ok = await attempt(() =>
      app.api.createRule({
        category_id: category,
        effective_from: ruleFrom,
        note: ruleNote,
        shares: shares.map((s) => ({ household_id: s.household_id, basis_points: s.basis_points as number })),
      }),
    );
    if (ok) ruleFor = null;
  }
  function deleteRule(rule: Rule): void {
    if (confirm(m.confirm_delete_rule())) attempt(() => app.api.deleteRule(rule.id));
  }
  function split(rule: Rule): string {
    return rule.shares.map((share) => `${app.household(share.household_id)} ${percent(share.basis_points)}`).join(" · ");
  }

  // --- Settings ---
  let siteTitle = $state(app.title ?? "");
  let titleSaved = $state(false);
  async function saveTitle(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    titleSaved = false;
    let saved: { site_title: string } | undefined;
    if (await attempt(async () => (saved = await app.api.updateSettings({ site_title: siteTitle })))) {
      app.title = saved?.site_title || null;
      siteTitle = app.title ?? "";
      namePage(app.appName);
      titleSaved = true;
    }
  }
  async function toggleReconciliation(): Promise<void> {
    const wanted = !reconciliation;
    if (await attempt(() => app.api.updateSettings({ reconciliation_enabled: wanted }))) {
      reconciliation = wanted;
      if (app.me) app.me = { ...app.me, reconciliation_enabled: wanted };
    }
  }
</script>

<h1>{m.admin_title()}</h1>
{#if error}<p role="alert">{error}</p>{/if}

<section>
  <h2>{m.households_title()}</h2>
  <ul class="list">
    {#each app.households as household, index (household.id)}
      {const above = $derived(app.households[index - 1])}
      <li>
        <span class="what">
          <strong>{household.name} {#if !household.active}<small class="tag">{m.status_inactive()}</small>{/if}</strong>
          <small>{household.iban ? iban(household.iban) : m.bank_account_none()}</small>
        </span>
        <span class="row-actions">
          <button type="button" class="link" onclick={() => renameHousehold(household)}><Pencil />{m.edit()}</button>
          <button
            type="button"
            class="link"
            aria-expanded={bankFor === household.id}
            onclick={() => (bankFor = bankFor === household.id ? null : household.id)}><Landmark />{m.bank_account_title()}</button
          >
          {#if above}
            <button
              type="button"
              class="link"
              aria-label={m.move_up_label({ name: household.name })}
              title={m.move_up_label({ name: household.name })}
              onclick={() => saveHousehold(household, { position: above.position - 1 })}><ArrowUp />{m.move_up()}</button
            >
          {/if}
          <button type="button" class={["link", { danger: household.active }]} onclick={() => toggleHousehold(household)}>
            {#if household.active}<CircleOff />{:else}<RotateCcw />{/if}{household.active ? m.deactivate() : m.reactivate()}
          </button>
        </span>
      </li>
    {/each}
  </ul>
  {#key bankFor}
    {const banked = $derived(app.households.find((household) => household.id === bankFor))}
    {#if banked}
      <h3>{m.bank_account_title()}: {banked.name}</h3>
      <BankAccountForm household={banked} />
    {/if}
  {/key}
  <form class="inline" onsubmit={addHousehold}>
    <input bind:value={householdName} required maxlength="100" aria-label={m.household_add()} placeholder={m.household_add()} />
    <button type="submit"><Plus />{m.add()}</button>
  </form>
</section>

<section>
  <h2>{m.people_title()}</h2>
  <ul class="list">
    {#each people as person (person.id)}
      <li>
        <span class="what">
          <strong>{person.name}</strong>
          <small>
            {person.login} · {app.household(person.household_id)} · {person.role === "admin" ? m.role_admin() : m.role_member()}
            {#if !person.active}· {m.person_cannot_log_in()}
            {:else if person.invited_until}· {m.link_valid_until({ date: moment(person.invited_until) })}
            {:else if person.has_password === false}· {m.person_no_password()}{/if}
          </small>
        </span>
        <span class="row-actions">
          <button type="button" class="link" onclick={() => editPerson(person)}><Pencil />{m.edit()}</button>
          {#if person.active}
            <button type="button" class="link" onclick={() => sendLink(person)}>
              {#if person.has_password}<KeyRound />{m.reset_link()}{:else}<Link />{m.invitation_link()}{/if}
            </button>
          {/if}
          {#if person.invited_until}
            <button type="button" class="link danger" onclick={() => cancelLink(person)}><CircleOff />{m.cancel_link()}</button>
          {/if}
        </span>
      </li>
    {/each}
  </ul>
  {#if personForm}
    <form class="card" onsubmit={savePerson}>
      <div class="grid">
        <label>{m.field_name()}<input bind:value={personForm.name} required maxlength="100" /></label>
        <label>{m.field_login()}<input bind:value={personForm.login} required maxlength="100" autocapitalize="none" /></label>
        <label>
          {m.field_household()}
          <select bind:value={personForm.householdId}>
            {#each app.households as household (household.id)}<option value={String(household.id)}>{household.name}</option>{/each}
          </select>
        </label>
        <label>
          {m.field_role()}
          <select bind:value={personForm.role}>
            <option value="member">{m.role_member()}</option>
            <option value="admin">{m.role_admin()}</option>
          </select>
        </label>
        <label>
          {m.language_label()}
          <select bind:value={personForm.language}>
            <option value="">{m.language_browser()}</option>
            {#each locales as locale (locale)}<option value={locale}>{LANGUAGE_NAMES[locale]}</option>{/each}
          </select>
        </label>
        <label>
          {personForm.id === null ? m.field_first_password() : m.field_reset_password()}
          <input type="password" bind:value={personForm.password} minlength="10" autocomplete="new-password" />
        </label>
        {#if channels.includes("email")}
          <label>{m.field_email()}<input type="email" bind:value={personForm.email} maxlength="254" autocomplete="off" /></label>
        {/if}
        {#if channels.includes("signal")}
          <label>{m.field_phone()}<input type="tel" bind:value={personForm.phone} maxlength="30" autocomplete="off" /></label>
        {/if}
        {#if personForm.id !== null}
          <label class="check"><input type="checkbox" bind:checked={personForm.active} /> {m.person_can_log_in()}</label>
        {/if}
      </div>
      <div class="actions">
        <button type="submit">{m.save()}</button>
        <button type="button" class="secondary" onclick={() => (personForm = null)}>{m.cancel()}</button>
      </div>
    </form>
  {:else}
    <button type="button" class="secondary" onclick={newPerson}><Plus />{m.person_add()}</button>
  {/if}
  {#if link}
    {const title = $derived(link.reset ? m.reset_link_for({ name: link.name }) : m.invitation_link_for({ name: link.name }))}
    <div class="card link-panel" role="region" aria-label={title}>
      <strong>{title}</strong>
      <form class="inline" onsubmit={(event) => event.preventDefault()}>
        <input readonly value={link.url} aria-label={title} onfocus={(event) => event.currentTarget.select()} />
        <CopyButton text={link.url} labels={{ copy: m.copy(), copied: m.copied(), failed: m.copy_failed() }} icon={Copy} copiedIcon={Check} />
      </form>
      <small class="muted">{m.link_expires({ date: moment(link.expires) })}</small>
    </div>
  {/if}
</section>

<section>
  <h2>{m.categories_title()}</h2>
  <p class="muted">{m.rule_hint()}</p>
  {#each app.categories as category (category.id)}
    {const own = $derived(rules.filter((rule) => rule.category_id === category.id))}
    <article class="card">
      <div class="heading">
        <h3>{category.name} {#if !category.active}<small class="tag">{m.status_inactive()}</small>{/if}</h3>
        <span class="row-actions">
          <button type="button" class="link" onclick={() => newRule(category)}><Percent />{m.rule_add()}</button>
          <button type="button" class={["link", { danger: category.active }]} onclick={() => toggleCategory(category)}>
            {#if category.active}<CircleOff />{:else}<RotateCcw />{/if}{category.active ? m.deactivate() : m.reactivate()}
          </button>
        </span>
      </div>
      {#if own.length === 0}<p class="muted">{m.category_no_rule()}</p>{/if}
      <ul class="list">
        {#each own as rule (rule.id)}
          <li>
            <span class="what">
              <strong>{m.rule_since({ date: day(rule.effective_from) })}</strong>
              <small>{split(rule)}</small>
              {#if rule.note}<small>{rule.note}</small>{/if}
            </span>
            {#if rule.in_use}
              <small class="tag">{m.rule_in_use()}</small>
            {:else}
              <button type="button" class="link danger" onclick={() => deleteRule(rule)}><Trash2 />{m.rule_delete()}</button>
            {/if}
          </li>
        {/each}
      </ul>
      {#if ruleFor === category.id}
        <form onsubmit={saveRule}>
          <div class="grid">
            <label>{m.field_effective_from()}<input type="date" bind:value={ruleFrom} required /></label>
            {#each app.households as household (household.id)}
              <label>
                {household.name} (%)
                <input bind:value={ruleShares[household.id]} inputmode="decimal" required />
              </label>
            {/each}
            <label class="wide">{m.field_rule_note()}<input bind:value={ruleNote} maxlength="2000" /></label>
          </div>
          <p class={{ problem: ruleTotal !== 10_000 }}>{m.rule_total({ percent: percent(ruleTotal) })}</p>
          <div class="actions">
            <button type="submit" disabled={ruleTotal !== 10_000}>{m.save()}</button>
            <button type="button" class="secondary" onclick={() => (ruleFor = null)}>{m.cancel()}</button>
          </div>
        </form>
      {/if}
    </article>
  {/each}
  <form class="inline" onsubmit={addCategory}>
    <input bind:value={categoryName} required maxlength="100" aria-label={m.category_add()} placeholder={m.category_add()} />
    <button type="submit"><Plus />{m.add()}</button>
  </form>
</section>

<section>
  <h2>{m.settings_title()}</h2>
  <form class="setting" onsubmit={saveTitle}>
    <label for="site-title">{m.setting_site_title()}</label>
    <div class="field-row">
      <input id="site-title" bind:value={siteTitle} maxlength="60" placeholder={m.app_name()} />
      <button type="submit">{m.setting_site_title_save()}</button>
    </div>
    <small class="hint">{m.setting_site_title_hint({ name: m.app_name() })}</small>
    {#if titleSaved}<p class="note">{m.saved()}</p>{/if}
  </form>
  <div class="setting">
    <label class="check">
      <input type="checkbox" checked={reconciliation} onchange={toggleReconciliation} />
      {m.setting_reconciliation()}
    </label>
    <small class="hint">{m.setting_reconciliation_hint()}</small>
  </div>
</section>
