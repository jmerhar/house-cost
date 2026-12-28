<script lang="ts">
  // Where a household is paid, with a button to copy its IBAN; nothing when it has given none.
  import Copy from "@lucide/svelte/icons/copy";
  import type { Household } from "./api";
  import { iban } from "./format";
  import { m } from "../paraglide/messages.js";

  let { household }: { household: Household | undefined } = $props();
  let copied = $state(false);

  /** Copy the IBAN without spaces, the form every bank's field accepts. */
  async function copy(): Promise<void> {
    if (!household) return;
    await navigator.clipboard?.writeText(household.iban);
    copied = true;
  }
</script>

{#if household?.iban}
  <span class="bank-account">
    <small>{m.bank_account_pay_to({ iban: iban(household.iban), holder: household.account_holder })}</small>
    <button type="button" class="link" aria-label={m.copy_iban_label({ name: household.name })} onclick={copy}>
      <Copy />{copied ? m.copied() : m.copy()}
    </button>
  </span>
{/if}

<style>
  .bank-account {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.25rem 0.75rem;
    overflow-wrap: anywhere;
  }
</style>
