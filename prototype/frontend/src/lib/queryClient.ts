import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "@/lib/api";

/** One retry for a network or server fault; never for a 4xx, which a retry won't change. */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failures, error) => !(error instanceof ApiError && error.status < 500) && failures < 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}
