// src/assets/digitalTwinLogo.jsx
export default function DigitalTwinLogo({ size = 50 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="100" cy="100" r="80" stroke="#00BFFF" strokeWidth="8" />
      <circle cx="100" cy="100" r="45" stroke="#0080FF" strokeWidth="8" />
      <circle cx="100" cy="100" r="12" fill="#00BFFF" />
      <path
        d="M40 70 C80 40, 120 40, 160 70"
        stroke="#00E0FF"
        strokeWidth="5"
        strokeLinecap="round"
      />
      <path
        d="M40 130 C80 160, 120 160, 160 130"
        stroke="#00E0FF"
        strokeWidth="5"
        strokeLinecap="round"
      />
    </svg>
  );
}
