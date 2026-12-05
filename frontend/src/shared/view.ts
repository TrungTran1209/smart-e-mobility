import type { Clock, Hub, User } from "./api";
import type { Action } from "./hooks";
export interface PageProps {
  user: User;
  hubs: Hub[];
  clock: Clock;
  revision: number;
  busy: boolean;
  run: Action;
  refresh: () => void;
  go: (page: string) => void;
}
