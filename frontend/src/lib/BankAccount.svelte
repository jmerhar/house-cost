<script lang="ts">
  // Where a household is paid, as a bank's transfer form asks for it: the beneficiary, the IBAN
  // and, when there is one, the amount, each that is typed into a bank app with a button to copy
  // it. Nothing when the household has given no account.
  import Check from "@lucide/svelte/icons/check";
  import Copy from "@lucide/svelte/icons/copy";
  import { CopyButton } from "@jmerhar/jigkit/clipboard/svelte";
  import type { Household } from "./api";
  import { amountInput, euros, iban } from "./format";
  import { m } from "../paraglide/messages.js";

  let { household, amountCents = null }: { household: Household | undefined; amountCents?: number | null } = $props();
  const labels = { copy: m.copy(), copied: m.copied(), failed: m.copy_failed() };
</script>

{#if household?.iban}
  <dl class="slip">
    <dt>{m.bank_account_beneficiary()}</dt>
    <dd>{household.account_holder}</dd>
    <dt>{m.field_iban()}</dt>
    <dd>
      <span class="iban">{iban(household.iban)}</span>
      <!-- Copied without spaces, the form every bank's field accepts. -->
      <CopyButton
        text={household.iban}
        {labels}
        label={m.copy_iban_label({ name: household.name })}
        iconOnly
        icon={Copy}
        copiedIcon={Check}
        class="icon-button"
      />
    </dd>
    {#if amountCents && amountCents > 0}
      <dt>{m.bank_account_amount()}</dt>
      <dd>
        <span>{euros(amountCents)}</span>
        <!-- Copied as an amount field is typed in the person's language: "455.46" or "455,46". -->
        <CopyButton
          text={amountInput(amountCents)}
          {labels}
          label={m.copy_amount_label()}
          iconOnly
          icon={Copy}
          copiedIcon={Check}
          class="icon-button"
        />
      </dd>
    {/if}
  </dl>
{/if}
