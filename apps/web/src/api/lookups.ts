import { env } from "../env";

export type ContactStatus = "verified" | "inferred" | "not_found";

export type ContactResult = {
  name: string;
  title: string;
  role_category: string;
  email: string | null;
  email_status: ContactStatus;
  phone: string | null;
  phone_status: ContactStatus;
  linkedin_url: string | null;
  source_url: string | null;
  notes: string | null;
};

export type LookupResult = {
  company_name: string;
  summary: string;
  contacts: ContactResult[];
};

export type Lookup = {
  id: string;
  company_name: string;
  address: string | null;
  status: "pending" | "running" | "completed" | "failed";
  error: string | null;
  result: LookupResult | null;
  created_at: string;
  updated_at: string;
};

const base = env.VITE_API_URL.replace(/\/+$/u, "");

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(`${base}/api/lookups${path}`, {
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    ...init,
  });
  const body: unknown = await response.json().catch(() => undefined);
  if (!response.ok) {
    const detail = (body as { detail?: unknown } | undefined)?.detail;
    throw new Error(
      typeof detail === "string" ? detail : `The request failed (${response.status}).`
    );
  }
  return body as T;
};

export const createLookup = (companyName: string, address: string | null) =>
  request<Lookup>("", {
    method: "POST",
    body: JSON.stringify({ company_name: companyName, address }),
  });

export const listLookups = () => request<Lookup[]>("");

export const getLookup = (id: string) => request<Lookup>(`/${encodeURIComponent(id)}`);
