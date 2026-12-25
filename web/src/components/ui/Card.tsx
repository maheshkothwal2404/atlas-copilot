import type { ReactNode } from "react";

type CardProps = {
  title: string;
  children: ReactNode;
};

export default function Card({
  title,
  children,
}: CardProps) {
  return (
    <div className="bg-white rounded-card shadow p-5">
      <h2 className="text-lg font-semibold text-text-primary mb-3">
        {title}
      </h2>

      {children}
    </div>
  );
}