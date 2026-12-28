<script lang="ts">
  // Setting or removing the account a household is paid at: on the account page for a person's
  // own household, and on the admin page for any.
  import Trash2 from "@lucide/svelte/icons/trash-2";
  import { untrack } from "svelte";
  import type { Household } from "./api";
  import { useApp } from "./context";
  import { errorMessage } from "./errors";
  import { iban as grouped } from "./format";
  import { m } from "../paraglide/messages.js";

  let { household }: { household: Household } = $props();
  const app = useApp();

  // The fields start from the account as it was when the form opened; the households reloading
  // after a save does not overwrite what is being typed.
  let iban = $state(untrack(() => grouped(household.iban)));
  let holder = $state(untrack(() => household.account_holder));
  let error = $state("");
  let notice = $state("");
  let busy = $state(false);

  async function send(body: { iban: string; account_holder: string }, done: () => string): Promise<void> {
    error = "";
    notice = "";
    busy = true;
    try {
      const saved = await app.api.setBankAccount(household.id, body);
      iban = grouped(saved.iban);
      holder = saved.account_holder;
      // Saved by now: say so before reloading the households, which may fail on its own.
      notice = done();
      await app.refresh();
    } catch (failure) {
      error = errorMessage(failure);
    } finally {
      busy = false;
    }
  }

  function save(event: SubmitEvent): void {
    event.preventDefault();
    send({ iban, account_holder: holder }, m.bank_account_saved);
  }

  function remove(): void {
    if (!confirm(m.confirm_remove_bank_account({ name: household.name }))) return;
    send({ iban: "", account_holder: "" }, m.bank_account_removed);
  }
</script>

<form class="card" onsubmit={save}>
  <p class="muted">{m.bank_account_intro()}</p>
  <div class="grid">
    <label>
      {m.field_iban()}
      <input
        bind:value={iban}
        required
        maxlength="50"
        autocomplete="off"
        autocapitalize="characters"
        spellcheck="false"
        placeholder="PT50 0000 0000 0000 0000 0000 0"
      />
    </label>
    <label>
      {m.field_account_holder()}
      <input bind:value={holder} required maxlength="100" autocomplete="off" />
      <small>{m.field_account_holder_hint()}</small>
    </label>
  </div>
  {#if error}<p role="alert">{error}</p>{/if}
  {#if notice}<p class="note">{notice}</p>{/if}
  <div class="actions">
    <button type="submit" disabled={busy}>{busy ? m.saving() : m.bank_account_save()}</button>
    {#if household.iban}
      <button type="button" class="danger" disabled={busy} onclick={remove}><Trash2 />{m.bank_account_remove()}</button>
    {/if}
  </div>
</form>
