/**
 * Inline stroke icons. No icon dependency — each is a 24x24 viewBox drawn in
 * currentColor so it inherits whatever stage/semantic color wraps it.
 */
export type IconProps = { className?: string };

function svg(path: React.ReactNode) {
  return function Icon({ className = "h-4 w-4" }: IconProps) {
    return (
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={1.75}
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
        className={className}
      >
        {path}
      </svg>
    );
  };
}

/* --- stage icons --------------------------------------------------------- */

export const IconSpark = svg(
  <>
    <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
    <circle cx="12" cy="12" r="3.2" />
  </>,
);

export const IconTag = svg(
  <>
    <path d="M3.5 11.2V4.5A1 1 0 0 1 4.5 3.5h6.7a1 1 0 0 1 .7.3l8.3 8.3a1 1 0 0 1 0 1.4l-6.7 6.7a1 1 0 0 1-1.4 0L3.8 11.9a1 1 0 0 1-.3-.7Z" />
    <circle cx="7.8" cy="7.8" r="1.3" />
  </>,
);

export const IconSearch = svg(
  <>
    <circle cx="10.5" cy="10.5" r="6.5" />
    <path d="m20 20-4.6-4.6" />
  </>,
);

export const IconBriefcase = svg(
  <>
    <rect x="3" y="7.5" width="18" height="12.5" rx="2" />
    <path d="M8.5 7.5V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v1.5M3 12.5h18" />
  </>,
);

export const IconLayers = svg(
  <>
    <path d="m12 3 9 4.8-9 4.8-9-4.8L12 3Z" />
    <path d="m3 12.5 9 4.8 9-4.8M3 17l9 4.8 9-4.8" />
  </>,
);

export const IconTerminal = svg(
  <>
    <rect x="3" y="4" width="18" height="16" rx="2" />
    <path d="m7.5 9.5 2.5 2.5-2.5 2.5M13 15h4" />
  </>,
);

export const IconCoins = svg(
  <>
    <ellipse cx="12" cy="6.5" rx="7" ry="3" />
    <path d="M5 6.5v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5M5 11.5v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5" />
  </>,
);

export const IconTrend = svg(
  <>
    <path d="M3 17.5 9.5 11l4 4L21 7.5" />
    <path d="M15.5 7.5H21v5.5" />
  </>,
);

export const IconPitch = svg(
  <>
    <path d="M4 4h16v10H13l-4 3.5V14H4V4Z" />
    <path d="M8 8.5h8M8 11h5" />
  </>,
);

export const IconShield = svg(
  <>
    <path d="M12 3 4.5 6v6c0 4.4 3.1 8.2 7.5 9 4.4-.8 7.5-4.6 7.5-9V6L12 3Z" />
    <path d="m9 12 2.2 2.2L15.5 10" />
  </>,
);

export const IconPalette = svg(
  <>
    <path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.4 0 2-.9 2-1.8 0-1.4-1.2-1.7-1.2-2.8 0-.8.7-1.4 1.6-1.4h1.7A4.4 4.4 0 0 0 20.5 10c0-3.6-3.6-6.5-8.5-6.5Z" />
    <circle cx="8" cy="10" r="1.1" fill="currentColor" stroke="none" />
    <circle cx="12" cy="7.6" r="1.1" fill="currentColor" stroke="none" />
    <circle cx="15.8" cy="9.6" r="1.1" fill="currentColor" stroke="none" />
  </>,
);

/* --- ui icons ------------------------------------------------------------ */

export const IconCheck = svg(<path d="m4.5 12.5 5 5 10-11" />);
export const IconArrowLeft = svg(<path d="M19 12H5m0 0 6-6m-6 6 6 6" />);
export const IconArrowRight = svg(<path d="M5 12h14m0 0-6-6m6 6-6 6" />);
export const IconDownload = svg(
  <>
    <path d="M12 3.5v11m0 0 4-4m-4 4-4-4" />
    <path d="M4.5 16.5v2a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-2" />
  </>,
);
export const IconAlert = svg(
  <>
    <path d="M12 4.5 2.8 20h18.4L12 4.5Z" />
    <path d="M12 10v4.2M12 17.2h.01" />
  </>,
);
export const IconRefresh = svg(
  <>
    <path d="M20 12a8 8 0 1 1-2.6-5.9" />
    <path d="M20.5 4v4.5H16" />
  </>,
);
export const IconSun = svg(
  <>
    <circle cx="12" cy="12" r="4" />
    <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" />
  </>,
);
export const IconMoon = svg(<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z" />);
export const IconDoc = svg(
  <>
    <path d="M6 3h7.5L19 8.5V21H6V3Z" />
    <path d="M13 3v6h6M9 13h6M9 16.5h6" />
  </>,
);
export const IconWindow = svg(
  <>
    <rect x="3" y="4.5" width="18" height="15" rx="2" />
    <path d="M3 9h18M6.5 6.8h.01M9 6.8h.01" />
  </>,
);
export const IconChevron = svg(<path d="m8 10 4 4 4-4" />);
export const IconStop = svg(<rect x="6" y="6" width="12" height="12" rx="2" />);
export const IconClock = svg(
  <>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 7v5.2l3.2 2" />
  </>,
);
export const IconRocket = svg(
  <>
    <path d="M12 3c3.5 2 5.5 5.5 5.5 9.5L15 15H9l-2.5-2.5C6.5 8.5 8.5 5 12 3Z" />
    <circle cx="12" cy="9.5" r="1.6" />
    <path d="M9 15c-1.5 1-2 2.6-2 4.5 1.9 0 3.5-.5 4.5-2M15 15c1.5 1 2 2.6 2 4.5-1.9 0-3.5-.5-4.5-2" />
  </>,
);
