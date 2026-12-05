export default function Brand() {
  return (
    <div className="brand">
      <span>
        <svg viewBox="0 0 64 64" width="24" height="24" fill="none" aria-hidden="true">
          <path
            d="M13 17L29 48.5C30.2 50.9 33.8 50.9 35 48.5L51 17"
            stroke="currentColor"
            strokeWidth="7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M34.4 13L27.2 26H32.6L29.6 36L37.6 22.4H32.2L34.4 13Z"
            fill="#e0f2fe"
          />
          <circle cx="32" cy="49.5" r="3.4" fill="#7dd3fc" />
        </svg>
      </span>
      <div>
        <strong>
          velo<span>hub</span>
        </strong>
        <small>SMART E-MOBILITY HUB</small>
      </div>
    </div>
  );
}
