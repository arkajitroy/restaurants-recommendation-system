import { useCallback, useState } from "react";

export interface GeolocationCoords {
  lat: number;
  lng: number;
}

export interface UseGeolocationResult {
  isLocating: boolean;
  error: string | null;
  locate: (onSuccess: (coords: GeolocationCoords) => void) => void;
  clearError: () => void;
}

export function useGeolocation(): UseGeolocationResult {
  const [isLocating, setIsLocating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => setError(null), []);

  const locate = useCallback((onSuccess: (coords: GeolocationCoords) => void) => {
    if (typeof navigator === "undefined" || !("geolocation" in navigator)) {
      setError("Geolocation is not supported by your browser.");
      return;
    }

    setIsLocating(true);
    setError(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setIsLocating(false);
        onSuccess({
          lat: Number(position.coords.latitude.toFixed(4)),
          lng: Number(position.coords.longitude.toFixed(4)),
        });
      },
      (geoError) => {
        setIsLocating(false);
        switch (geoError.code) {
          case geoError.PERMISSION_DENIED:
            setError("Location permission denied. Enter your area manually.");
            break;
          case geoError.POSITION_UNAVAILABLE:
            setError("Location unavailable. Enter your area manually.");
            break;
          case geoError.TIMEOUT:
            setError("Location request timed out. Enter your area manually.");
            break;
          default:
            setError("Could not detect location. Enter your area manually.");
        }
      },
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 300_000 },
    );
  }, []);

  return { isLocating, error, locate, clearError };
}
