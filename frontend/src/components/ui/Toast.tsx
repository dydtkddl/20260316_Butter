"use client";

import { useEffect } from "react";

export interface ToastState {
  message: string;
  variant: "success" | "error" | "info";
}

interface ToastProps {
  toast: ToastState | null;
  onClose: () => void;
}

const toastStyles: Record<ToastState["variant"], string> = {
  success: "border-[#1f6c3c33] bg-[#eefbf1] text-[#19552f]",
  error: "border-[#7d1f1f33] bg-[#fff4f4] text-[#7d1f1f]",
  info: "border-[#2f4a7733] bg-[#f0f5ff] text-[#2b4977]",
};

export function Toast({ toast, onClose }: ToastProps) {
  useEffect(() => {
    if (!toast) {
      return undefined;
    }

    const timeoutId = window.setTimeout(onClose, 2600);
    return () => window.clearTimeout(timeoutId);
  }, [onClose, toast]);

  if (!toast) {
    return null;
  }

  return (
    <div className="pointer-events-none fixed inset-x-0 top-4 z-50 flex justify-center px-4">
      <div
        className={`rounded-full border px-4 py-2 text-sm font-medium shadow-lg backdrop-blur ${toastStyles[toast.variant]}`}
      >
        {toast.message}
      </div>
    </div>
  );
}
