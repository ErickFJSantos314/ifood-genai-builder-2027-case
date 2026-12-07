import React from "react";

interface BagzinhoAvatarProps {
  size?: "xs" | "sm" | "md" | "lg" | "xl";
  showStatusDot?: boolean;
  className?: string;
}

const SIZE_CLASSES: Record<NonNullable<BagzinhoAvatarProps["size"]>, string> = {
  xs: "h-5 w-5",
  sm: "h-8 w-8",
  md: "h-11 w-11",
  lg: "h-14 w-14",
  xl: "h-20 w-20",
};

const DOT_CLASSES: Record<NonNullable<BagzinhoAvatarProps["size"]>, string> = {
  xs: "h-1.5 w-1.5 right-0 bottom-0 ring-1",
  sm: "h-2.5 w-2.5 right-0 bottom-0 ring-2",
  md: "h-3 w-3 right-0 bottom-0 ring-2",
  lg: "h-3.5 w-3.5 right-0.5 bottom-0.5 ring-2",
  xl: "h-4 w-4 right-1 bottom-1 ring-2",
};

export const BagzinhoAvatar: React.FC<BagzinhoAvatarProps> = ({
  size = "md",
  showStatusDot = false,
  className = "",
}) => {
  return (
    <div className={`relative inline-flex shrink-0 ${SIZE_CLASSES[size]} ${className}`}>
      <img
        src="/bagzinho.jpg"
        alt="Bagzinho iFood"
        className="h-full w-full rounded-full border border-[#F8C5CC] bg-white object-contain p-0.5 shadow-xs"
      />
      {showStatusDot && (
        <span
          className={`absolute rounded-full bg-emerald-500 ring-white ${DOT_CLASSES[size]}`}
          title="Bagzinho disponível"
          aria-hidden="true"
        />
      )}
    </div>
  );
};
