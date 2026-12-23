const LOCAL_AUTH_ORIGIN = "https://tripwise.invalid";

export function getSafeAuthReturnPath(candidate: string | null): string {
  if (!candidate || !candidate.startsWith("/") || candidate.startsWith("//")) {
    return "/dashboard";
  }

  try {
    const target = new URL(candidate, LOCAL_AUTH_ORIGIN);
    if (
      target.origin !== LOCAL_AUTH_ORIGIN ||
      target.pathname === "/login" ||
      target.pathname === "/register"
    ) {
      return "/dashboard";
    }

    return `${target.pathname}${target.search}${target.hash}`;
  } catch {
    return "/dashboard";
  }
}

export function getAuthPageHref(path: string, search: string): string {
  const returnPath = getSafeAuthReturnPath(new URLSearchParams(search).get("next"));
  return returnPath === "/dashboard"
    ? path
    : `${path}?next=${encodeURIComponent(returnPath)}`;
}
