import { Icon } from "./ui";

export default function Brand() {
  return (
    <div className="brand">
      <span>
        <Icon name="bolt" size={24} />
      </span>
      <div>
        <strong>
          campus<span>move</span>
        </strong>
        <small>SMART E-MOBILITY HUB</small>
      </div>
    </div>
  );
}
