import { Check, ChevronDown, Crosshair, Loader2, MapPin } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { SUGGESTED_LOCATIONS } from "../../lib/constants";
import { cn } from "../../lib/utils";
import type { LocationInput } from "../search/recommend-schema";
import { useGeolocation } from "./useGeolocation";

export interface LocationPickerProps {
  value: LocationInput;
  onChange: (next: LocationInput) => void;
}

export function LocationPicker({ value, onChange }: LocationPickerProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [draftLabel, setDraftLabel] = useState(value.label);
  const containerRef = useRef<HTMLDivElement>(null);
  const inputId = useId();
  const { isLocating, error: geoError, locate, clearError } = useGeolocation();

  useEffect(() => {
    if (!isOpen) {
      return;
    }
    function handleOutsideClick(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [isOpen]);

  function handleApplyManual() {
    const trimmed = draftLabel.trim();
    if (!trimmed) {
      return;
    }
    const sameLabel = trimmed.toLowerCase() === value.label.trim().toLowerCase();
    onChange({
      label: trimmed,
      lat: sameLabel ? (value.lat ?? null) : null,
      lng: sameLabel ? (value.lng ?? null) : null,
    });
    clearError();
    setIsOpen(false);
  }

  function handleSelectPreset(preset: (typeof SUGGESTED_LOCATIONS)[number]) {
    setDraftLabel(preset.label);
    onChange({ label: preset.label, lat: preset.lat, lng: preset.lng });
    clearError();
    setIsOpen(false);
  }

  function handleToggleOpen() {
    if (!isOpen) {
      setDraftLabel(value.label);
    }
    setIsOpen((prev) => !prev);
  }

  function handleUseGeolocation() {
    locate((coords) => {
      const nextLabel = draftLabel.trim() || value.label || "Near me";
      setDraftLabel(nextLabel);
      onChange({
        label: nextLabel,
        lat: coords.lat,
        lng: coords.lng,
      });
      setIsOpen(false);
    });
  }

  const hasCoords = value.lat != null && value.lng != null;

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={handleToggleOpen}
        aria-expanded={isOpen}
        aria-haspopup="dialog"
        aria-label={`Location: ${value.label}`}
        className={cn(
          "inline-flex h-9 items-center gap-2 rounded-full border border-zinc-200 bg-white px-3.5 text-sm text-zinc-700 shadow-2xs transition-colors hover:border-zinc-300 hover:bg-zinc-50 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900",
          isOpen && "border-zinc-400 bg-zinc-50",
        )}
      >
        <MapPin className="h-3.5 w-3.5 shrink-0 text-zinc-500" aria-hidden="true" />
        <span className="max-w-[180px] truncate font-medium text-zinc-900 sm:max-w-[240px]">
          {value.label}
        </span>
        {hasCoords ? (
          <span
            className="hidden h-1.5 w-1.5 rounded-full bg-emerald-500 sm:inline-block"
            title="GPS coordinates attached"
          />
        ) : null}
        <ChevronDown
          className={cn(
            "h-3.5 w-3.5 shrink-0 text-zinc-400 transition-transform",
            isOpen && "rotate-180",
          )}
          aria-hidden="true"
        />
      </button>

      {isOpen ? (
        <div
          role="dialog"
          aria-label="Choose location"
          className="absolute right-0 z-30 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-2xl border border-zinc-200 bg-white p-4 shadow-lg sm:w-96"
        >
          <div className="space-y-3">
            <div>
              <label htmlFor={inputId} className="block text-xs font-medium text-zinc-700">
                Area &amp; city
              </label>
              <div className="mt-1.5 flex gap-2">
                <input
                  id={inputId}
                  type="text"
                  value={draftLabel}
                  onChange={(e) => setDraftLabel(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleApplyManual();
                    }
                  }}
                  placeholder="e.g. Salt Lake, Kolkata"
                  maxLength={200}
                  className="h-9 flex-1 rounded-lg border border-zinc-200 bg-white px-3 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-900 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={handleApplyManual}
                  disabled={!draftLabel.trim()}
                  className="h-9 rounded-lg bg-zinc-900 px-3 text-xs font-medium text-white transition-colors hover:bg-zinc-800 disabled:bg-zinc-200 disabled:text-zinc-500 cursor-pointer"
                >
                  Apply
                </button>
              </div>
              <p className="mt-1 text-[11px] text-zinc-500">
                Format as &ldquo;Area, City&rdquo; for best results.
              </p>
            </div>

            <div className="border-t border-zinc-100 pt-3">
              <button
                type="button"
                onClick={handleUseGeolocation}
                disabled={isLocating}
                className="flex w-full items-center justify-between rounded-lg border border-zinc-200 px-3 py-2 text-left text-xs font-medium text-zinc-700 transition-colors hover:bg-zinc-50 disabled:opacity-60 cursor-pointer"
              >
                <span className="inline-flex items-center gap-2">
                  {isLocating ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-zinc-600" aria-hidden="true" />
                  ) : (
                    <Crosshair className="h-3.5 w-3.5 text-zinc-600" aria-hidden="true" />
                  )}
                  {isLocating ? "Detecting coordinates..." : "Attach my GPS coordinates"}
                </span>
                {hasCoords ? (
                  <span className="text-[11px] text-emerald-700">
                    {value.lat?.toFixed(2)}, {value.lng?.toFixed(2)}
                  </span>
                ) : null}
              </button>
              {geoError ? (
                <p className="mt-1.5 text-xs text-rose-600" role="status">
                  {geoError}
                </p>
              ) : null}
            </div>

            <div className="border-t border-zinc-100 pt-3">
              <p className="mb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-400">
                Popular areas
              </p>
              <div className="space-y-1">
                {SUGGESTED_LOCATIONS.map((preset) => {
                  const selected = preset.label.toLowerCase() === value.label.toLowerCase();
                  return (
                    <button
                      key={preset.label}
                      type="button"
                      onClick={() => handleSelectPreset(preset)}
                      className={cn(
                        "flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs transition-colors cursor-pointer",
                        selected
                          ? "bg-zinc-100 font-medium text-zinc-900"
                          : "text-zinc-600 hover:bg-zinc-50 hover:text-zinc-900",
                      )}
                    >
                      <span>{preset.label}</span>
                      {selected ? (
                        <Check className="h-3.5 w-3.5 text-zinc-700" aria-hidden="true" />
                      ) : null}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
