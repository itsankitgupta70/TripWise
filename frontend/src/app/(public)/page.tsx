import { ClosingCta } from "@/components/landing/closing-cta";
import { DestinationShowcase } from "@/components/landing/destination-showcase";
import { DifferentiationSection } from "@/components/landing/differentiation-section";
import { HeroSection } from "@/components/landing/hero-section";
import { PromiseStrip } from "@/components/landing/promise-strip";
import { WorkflowSection } from "@/components/landing/workflow-section";

export default function PublicHomePage() {
  return (
    <>
      <HeroSection />
      <PromiseStrip />
      <DestinationShowcase />
      <WorkflowSection />
      <DifferentiationSection />
      <ClosingCta />
    </>
  );
}
