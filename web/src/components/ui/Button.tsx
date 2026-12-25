import type { ReactNode } from "react";

type ButtonProps = {
  children: ReactNode;
  variant?: "primary" | "secondary" | "danger";
  disabled?: boolean;
  onClick?: () => void;
};

export default function Button({
  children,
  variant = "primary",
  disabled = false,
  onClick,
}: ButtonProps) {
  const baseStyle =
    "px-4 py-2 rounded-lg font-medium transition";

  const variants = {
    primary: "bg-primary text-white hover:bg-primary-dark",
    secondary: "bg-slate-200 text-slate-800",
    danger: "bg-danger text-white",
  };

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className={`${baseStyle} ${variants[variant]}`}
    >
      {children}
    </button>
  );
}