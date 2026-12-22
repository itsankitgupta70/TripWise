"use client";

import { useState } from "react";
import { AlertCircle, Loader2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { getUserErrorMessage } from "@/lib/errors";
import { mvpApi } from "@/services/mvp-api";

interface DeleteTripDialogProps {
  tripId: string;
  tripTitle: string;
  onDeleted: (tripId: string) => void;
  className?: string;
}

/**
 * Reusable confirmation dialog matching TripWise AI's design system.
 * Uses the existing DELETE /api/v1/trips/{trip_id} endpoint.
 * Stops event propagation so clicking the trash icon never opens the parent card link.
 */
export function DeleteTripDialog({
  tripId,
  tripTitle,
  onDeleted,
  className,
}: DeleteTripDialogProps) {
  const [open, setOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConfirm = async () => {
    setDeleting(true);
    setError(null);
    try {
      await mvpApi.deleteTrip(tripId);
      setOpen(false);
      onDeleted(tripId);
      toast.success("Trip deleted permanently");
    } catch (err) {
      const msg = getUserErrorMessage(
        err,
        "Could not delete this trip. Please try again."
      );
      setError(msg);
      toast.error(msg);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!deleting) {
          setOpen(next);
          if (!next) setError(null);
        }
      }}
    >
      <DialogTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={`Delete ${tripTitle}`}
          title={`Delete ${tripTitle}`}
          className={className ?? "h-9 w-9 text-warm-gray-700 hover:bg-[#f7e4e2] hover:text-destructive"}
          onClick={(e) => {
            e.stopPropagation();
          }}
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      </DialogTrigger>

      <DialogContent
        onClick={(e) => {
          e.stopPropagation();
        }}
      >
        <DialogHeader>
          <DialogTitle>Delete Trip</DialogTitle>
          <DialogDescription>
            Are you sure you want to delete this trip?{" "}
            <strong className="text-charcoal">{tripTitle}</strong> and its saved
            itinerary, budget history, and agent logs will be permanently
            removed from PostgreSQL.
          </DialogDescription>
        </DialogHeader>

        {error ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-destructive/25 bg-[#f7e4e2] p-3 font-sans text-[13px] text-destructive"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        ) : null}

        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            disabled={deleting}
            onClick={() => setOpen(false)}
          >
            Cancel
          </Button>
          <Button
            type="button"
            variant="destructive"
            disabled={deleting}
            onClick={() => void handleConfirm()}
          >
            {deleting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Deleting...
              </>
            ) : (
              <>
                <Trash2 className="h-4 w-4" />
                Delete Trip
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
