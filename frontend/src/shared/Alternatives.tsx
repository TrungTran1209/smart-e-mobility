import type { Redirect } from "./api";
import { number } from "./api";
import { useResource } from "./hooks";
import { Button, Icon, Loading, ErrorState } from "./ui";
export function Alternatives({
  hubId,
  intent,
  revision,
  select,
}: {
  hubId: string;
  intent: string;
  revision: number;
  select: (id: string) => void;
}) {
  const state = useResource<Redirect>(
    `/mobility/hubs/${hubId}/alternatives?intent=${intent}`,
    revision,
  );
  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.reload} />;
  if (!state.data?.should_redirect) return null;
  return (
    <aside className="redirect-box">
      <div className="inline">
        <span className="icon-tile">
          <Icon name="arrows" />
        </span>
        <div>
          <h3>Thử một Hub gần đây</h3>
          <p className="small muted">Gợi ý theo khoảng cách, tài nguyên và mức bận hiện tại.</p>
        </div>
      </div>
      {state.data.alternatives.map((hub) => (
        <div className="redirect-row" key={hub.hub_id}>
          <div>
            <strong>{hub.name}</strong>
            <p className="small muted">
              {number(hub.distance_meters)} m · khoảng {hub.walk_minutes} phút đi bộ ·{" "}
              {number(hub.redirect_score, 1)} điểm
            </p>
            <p className="small">{hub.reason}</p>
          </div>
          <Button variant="secondary" onClick={() => select(hub.hub_id)}>
            Xem Hub
            <Icon name="arrow" size={16} />
          </Button>
        </div>
      ))}
      {!state.data.alternatives.length && <p>{state.data.empty_reason}</p>}
    </aside>
  );
}
