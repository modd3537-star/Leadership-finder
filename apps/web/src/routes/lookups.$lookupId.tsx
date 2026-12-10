import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { ContactResult, ContactStatus, getLookup } from "../api/lookups";

const StatusPill = ({ status, value }: { status: ContactStatus; value: string | null }) => {
  if (value === null || value === "") return <span className="text-stone-400">—</span>;
  const style =
    status === "verified"
      ? "bg-emerald-100 text-emerald-800"
      : "bg-amber-100 text-amber-800";
  const label = status === "verified" ? "verified" : "inferred";
  return (
    <span className="flex flex-wrap items-center gap-2">
      <span>{value}</span>
      <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${style}`}>{label}</span>
    </span>
  );
};

const ContactRow = ({ contact }: { contact: ContactResult }) => (
  <tr className="border-b border-stone-200 last:border-0">
    <td className="px-3 py-3 align-top">
      <span className="font-medium">{contact.name}</span>
      <span className="block text-sm text-stone-500">{contact.title}</span>
    </td>
    <td className="px-3 py-3 align-top">
      <StatusPill status={contact.email_status} value={contact.email} />
    </td>
    <td className="px-3 py-3 align-top">
      <StatusPill status={contact.phone_status} value={contact.phone} />
    </td>
    <td className="px-3 py-3 align-top">
      {contact.linkedin_url !== null && contact.linkedin_url !== "" ? (
        <a
          href={contact.linkedin_url}
          target="_blank"
          rel="noreferrer"
          className="text-sky-700 underline"
        >
          LinkedIn
        </a>
      ) : (
        <span className="text-stone-400">—</span>
      )}
    </td>
    <td className="px-3 py-3 align-top text-sm">
      {contact.source_url !== null && contact.source_url !== "" ? (
        <a
          href={contact.source_url}
          target="_blank"
          rel="noreferrer"
          className="text-sky-700 underline"
        >
          Source
        </a>
      ) : (
        <span className="text-stone-400">—</span>
      )}
      {contact.notes !== null && contact.notes !== "" && (
        <span className="mt-1 block text-stone-500">{contact.notes}</span>
      )}
    </td>
  </tr>
);

const ROLE_LABELS: Record<string, string> = {
  ceo: "CEO",
  cfo: "CFO",
  coo: "COO",
  cto: "CTO",
  founder: "Founder",
  owner: "Owner",
  other_executive: "Executive",
};

const LookupDetail = () => {
  const { lookupId } = Route.useParams();
  const queryClient = useQueryClient();
  const lookup = useQuery({
    queryKey: ["lookup", lookupId],
    queryFn: () => getLookup(lookupId),
    refetchInterval: (query) =>
      query.state.data !== undefined &&
      (query.state.data.status === "pending" || query.state.data.status === "running")
        ? 5_000
        : false,
  });

  const data = lookup.data;
  useEffect(() => {
    if (data !== undefined && (data.status === "completed" || data.status === "failed")) {
      queryClient.invalidateQueries({ queryKey: ["lookups"] });
    }
  }, [data?.status, data, queryClient]);

  return (
    <main className="mx-auto flex min-h-full max-w-4xl flex-col gap-6 p-8">
      <a href="/" className="text-sm text-stone-500 hover:text-stone-800">
        ← All lookups
      </a>
      {lookup.isPending && <p className="text-stone-500">Loading…</p>}
      {lookup.isError && (
        <p className="text-red-700">{(lookup.error as Error).message}</p>
      )}
      {data !== undefined && (
        <>
          <header className="flex flex-col gap-1">
            <h1 className="text-2xl font-semibold">{data.company_name}</h1>
            {data.address !== null && <p className="text-stone-500">{data.address}</p>}
            <p className="text-sm text-stone-500">
              Requested {new Date(data.created_at).toLocaleString()}
            </p>
          </header>

          {data.status === "failed" && (
            <p className="rounded-lg bg-red-50 p-4 text-red-800">
              This lookup failed. {data.error ?? "Please try again."}
            </p>
          )}
          {(data.status === "pending" || data.status === "running") && (
            <div className="flex items-center gap-3 rounded-lg border border-stone-200 bg-white p-4">
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-stone-300 border-t-stone-700" />
              <span>
                Researching {data.company_name}'s leadership and their direct contact details.
                This usually takes a few minutes — the page updates itself.
              </span>
            </div>
          )}

          {data.result !== null && (
            <>
              {data.result.summary !== "" && (
                <p className="text-stone-600">{data.result.summary}</p>
              )}
              {data.result.contacts.length === 0 ? (
                <p className="text-stone-500">
                  No C-suite, founder or owner records were found for this company.
                </p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-stone-200 bg-white">
                  <table className="w-full min-w-[640px] text-left text-sm">
                    <thead className="bg-stone-50 text-xs uppercase text-stone-500">
                      <tr>
                        <th className="px-3 py-2 font-medium">Person</th>
                        <th className="px-3 py-2 font-medium">Direct email</th>
                        <th className="px-3 py-2 font-medium">Direct phone</th>
                        <th className="px-3 py-2 font-medium">Profile</th>
                        <th className="px-3 py-2 font-medium">Source</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.result.contacts.map((contact) => (
                        <ContactRow key={`${contact.name}-${contact.title}`} contact={contact} />
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="text-xs text-stone-400">
                Contacts come from public sources only. "Inferred" addresses were constructed from
                a published email pattern and are not confirmed.
              </p>
            </>
          )}
        </>
      )}
    </main>
  );
};

export const Route = createFileRoute("/lookups/$lookupId")({
  component: LookupDetail,
});
