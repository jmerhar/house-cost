import { fireEvent, screen, waitFor } from "@testing-library/svelte";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ADMIN, CATEGORIES, LUCIA, MEMBER, OWNERS, PEOPLE, RULES, appFor, fakeApi, refuse, renderPage } from "../testing";
import Account from "./Account.svelte";
import Admin from "./Admin.svelte";
import Balances from "./Balances.svelte";
import Settlements from "./Settlements.svelte";

afterEach(() => {
  vi.restoreAllMocks();
  history.replaceState(null, "", "/");
});

const balance = (household: typeof LUCIA, cents: number) => ({
  household_id: household.id,
  name: household.name,
  paid_cents: 0,
  share_cents: 0,
  adjustment_cents: 0,
  sent_cents: 0,
  received_cents: 0,
  balance_cents: cents,
});

function clipboard() {
  const writeText = vi.fn(async () => undefined);
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  return writeText;
}

/** The slip that says where to pay: its labels and values, in order. */
function slip(): string[] {
  const list = document.querySelector("dl.slip");
  return list ? [...list.children].map((child) => child.firstChild?.textContent?.trim() ?? "") : [];
}

describe("Where to pay", () => {
  it("shows the beneficiary, IBAN and amount of a suggested payment, and copies the IBAN and amount", async () => {
    const writeText = clipboard();
    const { api } = fakeApi({
      "GET /balances": {
        households: [balance(LUCIA, -500), balance(OWNERS, 500)],
        transfers: [{ from_id: LUCIA.id, to_id: OWNERS.id, amount_cents: 500 }],
      },
    });
    renderPage(Balances, appFor(api));

    await screen.findByText("Tiago Silva");
    expect(slip()).toEqual(["Beneficiary", "Tiago Silva", "IBAN", "PT50 0002 0123 1234 5678 9015 4", "Amount", "€5.00"]);
    await fireEvent.click(screen.getByRole("button", { name: "Copy Tiago + Marta's IBAN" }));
    expect(writeText).toHaveBeenLastCalledWith("PT50000201231234567890154");
    expect(await screen.findByRole("button", { name: "Copied" })).toHaveAttribute("data-copied");

    await fireEvent.click(screen.getByRole("button", { name: "Copy the amount" }));
    expect(writeText).toHaveBeenLastCalledWith("5.00");
    expect(await screen.findAllByRole("button", { name: "Copied" })).toHaveLength(2);
  });

  it("shows nothing for a household that has given no account", async () => {
    const { api } = fakeApi({
      "GET /balances": {
        households: [balance(LUCIA, 500), balance(OWNERS, -500)],
        transfers: [{ from_id: OWNERS.id, to_id: LUCIA.id, amount_cents: 500 }],
      },
    });
    renderPage(Balances, appFor(api));

    expect(await screen.findByText("Tiago + Marta should pay Lúcia €5.00")).toBeInTheDocument();
    expect(slip()).toEqual([]);
  });

  it("shows the account of the household a transfer is recorded to, with the amount as typed", async () => {
    history.replaceState(null, "", `/settlements?from=${LUCIA.id}&to=${OWNERS.id}&amount=500`);
    const { api } = fakeApi({ "GET /settlements": [] });
    renderPage(Settlements, appFor(api));

    expect(await screen.findByLabelText("To")).toHaveValue(String(OWNERS.id));
    expect(slip()).toEqual(["Beneficiary", "Tiago Silva", "IBAN", "PT50 0002 0123 1234 5678 9015 4", "Amount", "€5.00"]);
    await fireEvent.input(screen.getByLabelText("Amount (€)"), { target: { value: "" } });
    expect(slip()).toEqual(["Beneficiary", "Tiago Silva", "IBAN", "PT50 0002 0123 1234 5678 9015 4"]);
    await fireEvent.change(screen.getByLabelText("From"), { target: { value: String(OWNERS.id) } });
    await fireEvent.change(screen.getByLabelText("To"), { target: { value: String(LUCIA.id) } });
    expect(slip()).toEqual([]);
  });
});

describe("Copying an IBAN", () => {
  const lucia = { ...LUCIA, iban: "GB82WEST12345698765432", account_holder: "Lúcia Costa" };

  it("says Copied only for the IBAN that was copied, when the payee changes", async () => {
    const writeText = clipboard();
    history.replaceState(null, "", `/settlements?from=${LUCIA.id}&to=${OWNERS.id}&amount=500`);
    const { api } = fakeApi({ "GET /settlements": [] });
    const app = appFor(api);
    app.households = [lucia, OWNERS];
    renderPage(Settlements, app);

    await fireEvent.click(await screen.findByRole("button", { name: "Copy Tiago + Marta's IBAN" }));
    expect(await screen.findByRole("button", { name: "Copied" })).toBeInTheDocument();
    await fireEvent.change(screen.getByLabelText("From"), { target: { value: String(OWNERS.id) } });
    await fireEvent.change(screen.getByLabelText("To"), { target: { value: String(LUCIA.id) } });

    expect(slip()).toContain("GB82 WEST 1234 5698 7654 32");
    expect(screen.getByRole("button", { name: "Copy Lúcia's IBAN" })).not.toHaveAttribute("data-copied");
    expect(screen.queryByRole("button", { name: "Copied" })).not.toBeInTheDocument();
    expect(writeText).toHaveBeenCalledOnce();
  });

  it.each([
    ["is not offered", undefined],
    ["refuses", { writeText: vi.fn(async () => Promise.reject(new Error("denied"))) }],
  ])("says it could not copy when the clipboard %s", async (_case, value) => {
    Object.defineProperty(navigator, "clipboard", { value, configurable: true });
    const { api } = fakeApi({
      "GET /balances": {
        households: [balance(LUCIA, -500), balance(OWNERS, 500)],
        transfers: [{ from_id: LUCIA.id, to_id: OWNERS.id, amount_cents: 500 }],
      },
    });
    renderPage(Balances, appFor(api));

    await fireEvent.click(await screen.findByRole("button", { name: "Copy Tiago + Marta's IBAN" }));

    expect(await screen.findByText("Could not copy. Select the text and copy it yourself.")).toHaveAttribute("role", "status");
    expect(screen.queryByRole("button", { name: "Copied" })).not.toBeInTheDocument();
  });
});

describe("Setting a bank account", () => {
  const sessionRoutes = { "GET /auth/sessions": [], "GET /auth/passkeys": [] };

  it("lets a member set their own household's account from their account page", async () => {
    let households = [LUCIA, OWNERS];
    const { api, calls } = fakeApi({
      ...sessionRoutes,
      "PUT /households/2/bank-account": () => {
        households = [LUCIA, { ...OWNERS, iban: "GB82WEST12345698765432", account_holder: "Marta Silva" }];
        return households[1];
      },
      "GET /households": () => households,
      "GET /categories": CATEGORIES,
    });
    const app = appFor(api, MEMBER);
    renderPage(Account, app);

    const field = await screen.findByLabelText("IBAN");
    expect(field).toHaveValue("PT50 0002 0123 1234 5678 9015 4");
    expect(screen.getByLabelText(/^Account holder/)).toHaveValue("Tiago Silva");
    await fireEvent.input(field, { target: { value: "gb82 west 1234 5698 7654 32" } });
    await fireEvent.input(screen.getByLabelText(/^Account holder/), { target: { value: "Marta Silva" } });
    await fireEvent.click(screen.getByRole("button", { name: "Save bank account" }));

    expect(await screen.findByText("Bank account saved.")).toBeInTheDocument();
    expect(calls.find((c) => c.method === "PUT")!.body).toEqual({
      iban: "gb82 west 1234 5698 7654 32",
      account_holder: "Marta Silva",
    });
    expect(field).toHaveValue("GB82 WEST 1234 5698 7654 32");
    await waitFor(() => expect(app.households[1]!.iban).toBe("GB82WEST12345698765432"));
  });

  it("says it saved even when reloading the households afterwards fails", async () => {
    const { api } = fakeApi({
      ...sessionRoutes,
      "PUT /households/2/bank-account": OWNERS,
      "GET /households": refuse(500, "boom"),
      "GET /categories": CATEGORIES,
    });
    renderPage(Account, appFor(api, MEMBER));

    await fireEvent.click(await screen.findByRole("button", { name: "Save bank account" }));

    expect(await screen.findByText("Bank account saved.")).toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent("boom");
  });

  it("explains an IBAN the API refuses", async () => {
    const { api } = fakeApi({ ...sessionRoutes, "PUT /households/2/bank-account": refuse(422, "invalid_iban") });
    renderPage(Account, appFor(api, MEMBER));

    await fireEvent.click(await screen.findByRole("button", { name: "Save bank account" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("That is not an IBAN.");
  });

  it("removes the account only once that is confirmed", async () => {
    const ask = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
    const { api, calls } = fakeApi({
      ...sessionRoutes,
      "PUT /households/2/bank-account": { ...OWNERS, iban: "", account_holder: "" },
      "GET /households": [LUCIA, { ...OWNERS, iban: "", account_holder: "" }],
      "GET /categories": CATEGORIES,
    });
    renderPage(Account, appFor(api, MEMBER));
    const remove = await screen.findByRole("button", { name: "Remove" });

    await fireEvent.click(remove);
    expect(calls.some((c) => c.method === "PUT")).toBe(false);
    await fireEvent.click(remove);

    expect(await screen.findByText("Bank account removed.")).toBeInTheDocument();
    expect(ask).toHaveBeenCalledWith("Remove Tiago + Marta's bank account?");
    expect(calls.find((c) => c.method === "PUT")!.body).toEqual({ iban: "", account_holder: "" });
    expect(screen.getByLabelText("IBAN")).toHaveValue("");
    await waitFor(() => expect(screen.queryByRole("button", { name: "Remove" })).not.toBeInTheDocument());
  });

  it("lets an admin open any household's account from the admin page", async () => {
    const { api, calls } = fakeApi({
      "GET /people": PEOPLE,
      "GET /rules": RULES,
      "GET /households": [LUCIA, OWNERS],
      "GET /categories": CATEGORIES,
      "PUT /households/1/bank-account": { ...LUCIA, iban: "GB82WEST12345698765432", account_holder: "Lúcia" },
    });
    renderPage(Admin, appFor(api, ADMIN));

    expect(await screen.findByText("No bank account")).toBeInTheDocument();
    expect(screen.getByText("PT50 0002 0123 1234 5678 9015 4")).toBeInTheDocument();
    const forLucia = screen.getAllByRole("button", { name: "Bank account" })[0]!;
    await fireEvent.click(forLucia);
    expect(forLucia).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("heading", { name: "Bank account: Lúcia" })).toBeInTheDocument();
    await fireEvent.input(screen.getByLabelText("IBAN"), { target: { value: "GB82WEST12345698765432" } });
    await fireEvent.input(screen.getByLabelText(/^Account holder/), { target: { value: "Lúcia" } });
    await fireEvent.click(screen.getByRole("button", { name: "Save bank account" }));

    await waitFor(() => expect(calls.some((c) => c.path === "/households/1/bank-account")).toBe(true));
    await fireEvent.click(forLucia);
    expect(screen.queryByLabelText("IBAN")).not.toBeInTheDocument();
  });
});
