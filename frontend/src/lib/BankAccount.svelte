<script lang="ts">
  // Where a household is paid, with a button to copy its IBAN; nothing when it has given none.
  import Copy from "@lucide/svelte/icons/copy";
  import type { Household } from "./api";
  import { iban } from "./format";
  import { m } from "../paraglide/messages.js";

  let { household }: { household: Household | undefined } = $props();
  /** The IBAN last copied, so "Copied" is shown only while the one on screen is that one. */
  let copiedIban = $state("");
  let failed = $state(false);
  const copied = $derived(Boolean(household?.iban) && copiedIban === household?.iban);

  /** Copy the IBAN without spaces, the form every bank's field accepts. */
  async function copy(): Promise<void> {
    if (!household) return;
    const value = household.iban;
    failed = false;
    try {
      // Browsers offer the clipboard only on secure pages, and may refuse it: either way this
      // throws, and the person is told to copy it themselves.
      await navigator.clipboard.writeText(value);
      copiedIban = value;
    } catch {
      copiedIban = "";
      failed = true;
    }
  }
</script>

{#if household?.iban}
  <span class="bank-account">
    <small>{m.bank_account_pay_to({ iban: iban(household.iban), holder: household.account_holder })}</small>
    <button
      type="button"
      class="link"
      aria-label={copied ? m.copied() : m.copy_iban_label({ name: household.name })}
      onclick={copy}
    >
      <Copy />{copied ? m.copied() : m.copy()}
    </button>
    <small role="status">{failed ? m.copy_failed() : ""}</small>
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

  [role="status"]:empty {
    display: none;
  }
</style>
