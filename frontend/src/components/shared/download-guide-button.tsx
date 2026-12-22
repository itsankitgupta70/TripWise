"use client";

import { useState } from "react";
import { Download, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { getUserErrorMessage } from "@/lib/errors";
import { mvpApi } from "@/services/mvp-api";

interface DownloadGuideButtonProps {
  tripId: string;
  tripTitle: string;
  variant?: "default" | "outline" | "ghost";
  size?: "sm" | "default";
}

export function DownloadGuideButton({
  tripId,
  tripTitle,
  variant = "outline",
  size = "sm",
}: DownloadGuideButtonProps) {
  const [downloading, setDownloading] = useState(false);

  const handleDownload = async () => {
    if (downloading) return;
    setDownloading(true);
    try {
      const filename = await mvpApi.downloadTravelGuidePdf(tripId, tripTitle);
      toast.success(`Downloaded ${filename}`);
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setDownloading(false);
    }
  };

  return (
    <Button
      type="button"
      variant={variant}
      size={size}
      disabled={downloading}
      aria-label="Download Travel Guide PDF"
      onClick={() => void handleDownload()}
    >
      {downloading ? (
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
      ) : (
        <Download className="h-3.5 w-3.5" />
      )}
      {downloading ? "Preparing PDF..." : "Download Travel Guide"}
    </Button>
  );
}
