import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { FormEvent, useState } from "react";

import { createLookup, listLookups, Lookup } from "../api/lookups";
import { useAppName } from "../app-name";
import { useRootScreens } from "../root-screens";

// The paths the contributed starter screen shows, should a capability contribute one.
const STARTER_PATHS = {
  file: "apps/web/src/routes/index.tsx",
  directory: "apps/web/src/routes/",
};

const STATUS_STYLES: Record<Lookup["status"], string> = {
  pending: "bg-stone-100 text-stone-600",
  running: "bg-amber-100 text-amber-800",
  completed: "bg-emerald-100 text-emerald-800",
  failed: "bg-red-100 text-red-800",
};

const StatusBadge = ({ status }: { status: Lookup["status"] }) => (
  <span
    className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium capitalize ${STATUS_STYLES[status]}`}
  >
    {status}
  </span>
);

/** `/`: a contributed starter screen when there is one, else the app's own home page. */
const Home = () => {
  const { screens, texts } = useRootScreens();
  const appName = useAppName();
  const Starter = screens.Starter;
  if (Starter !== undefined) {
    return <Starter texts={texts} appName={appName} paths={STARTER_PATHS} />;
  }
  return <AppHome />;
};

const AppHome = () => {
  const appName = useAppName();
  const queryClient = useQueryClient();
  const [companyName, setCompanyName] = useState("");
  const [address, setAddress] = useState("");
  const [submitError, setSubmitError] = useState<string | null>(null);

  const lookups = useQuery({ queryKey: ["lookups"], queryFn: listLookups });

  const start = useMutation({
    mutationFn: () =>
      createLookup(companyName.trim(), address.trim() === "" ? null : address.trim()),
    onSuccess: (created) => {
      setCompanyName("");
      setAddress("");
      setSubmitError(null);
      queryClient.invalidateQueries({ queryKey: ["lookups"] });
      window.location.assign(`/lookups/${created.id}`);
    },
    onError: (error: Error) => setSubmitError(error.message),
  });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (companyName.trim().length >= 2) start.mutate();
  };

  return (
    <main className="mx-auto flex min-h-full max-w-3xl flex-col gap-8 p-8">
      <header>
        <p className="text-sm text-stone-500">Company leadership contact finder</p>
        <h1 className="text-3xl font-semibold">{appName}</h1>
        <p className="mt-2 text-stone-600">
          Enter a company — and an address when the name is ambiguous — and get its C-suite,
          founders and owners with their direct emails and phone numbers. Every contact says
          whether it was verified from a public source or inferred from a pattern.
        </p>
      </header>

      <form
        onSubmit={submit}
        className="flex flex-col gap-3 rounded-xl border border-stone-200 bg-white p-6 shadow-sm"
      >
        <label className="flex flex-col gap-1">
          <span className="text-sm font-medium">Company</span>
          <input
            value={companyName}
            onChange={(event) => setCompanyName(event.target.value)}
            placeholder="Acme Corp"
            required
            minLength={2}
            maxLength={200}
            className="rounded-lg border border-stone-300 px-3 py-2 focus:border-stone-500 focus:outline-none"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-sm font-medium">
            Address <span className="font-normal text-stone-500">(optional)</span>
          </span>
          <input
            value={address}
            onChange={(event) => setAddress(event.target.value)}
            placeholder="City, state or street address"
            maxLength={300}
            className="rounded-lg border border-stone-300 px-3 py-2 focus:border-stone-500 focus:outline-none"
          />
        </label>
        {submitError !== null && <p className="text-sm text-red-700">{submitError}</p>}
        <button
          type="submit"
          disabled={start.isPending || companyName.trim().length < 2}
          className="mt-1 self-start rounded-lg bg-stone-900 px-4 py-2 font-medium text-white hover:bg-stone-700 disabled:opacity-50"
        >
          {start.isPending ? "Starting…" : "Find leadership"}
        </button>
      </form>

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold">Recent lookups</h2>
        {lookups.isPending && <p className="text-sm text-stone-500">Loading…</p>}
        {lookups.isError && (
          <p className="text-sm text-red-700">{(lookups.error as Error).message}</p>
        )}
        {lookups.data !== undefined && lookups.data.length === 0 && (
          <p className="text-sm text-stone-500">No lookups yet.</p>
        )}
        <ul className="flex flex-col divide-y divide-stone-200 rounded-xl border border-stone-200 bg-white">
          {lookups.data?.map((lookup) => (
            <li key={lookup.id}>
              <a
                href={`/lookups/${lookup.id}`}
                className="flex items-center justify-between gap-4 px-4 py-3 hover:bg-stone-50"
              >
                <span className="flex flex-col">
                  <span className="font-medium">{lookup.company_name}</span>
                  {lookup.address !== null && (
                    <span className="text-sm text-stone-500">{lookup.address}</span>
                  )}
                </span>
                <StatusBadge status={lookup.status} />
              </a>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
