/** The six pages, in the header's tabs and the mobile page menu. */
export const NAV_ITEMS = [
  { to: "/digest", key: "nav.digest" },
  { to: "/qa", key: "nav.qa" },
  { to: "/follow-up", key: "nav.followUp" },
  { to: "/drafts", key: "nav.drafts" },
  { to: "/outbox", key: "nav.outbox" },
  { to: "/knowledge", key: "nav.knowledge" },
] as const;
