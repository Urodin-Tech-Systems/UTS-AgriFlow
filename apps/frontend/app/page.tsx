import Link from "next/link";
import { Button } from "@/components/ui/Button";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-4xl flex-col justify-center px-4 py-16 sm:px-6">
      <p className="text-sm font-semibold uppercase tracking-wide text-field-dark">Urodin Tech Systems</p>
      <h1 className="mt-3 text-4xl font-bold tracking-tight text-forest">UTS AgriFlow</h1>
      <p className="mt-2 text-xs font-semibold uppercase tracking-widest text-gold-dark">Connecting Agricultural Markets. Powering Agricultural Trade.</p>
      <p className="mt-6 max-w-2xl text-base text-inksoft">
        AgriFlow is a commercial agricultural platform for traders, aggregators and the organisations that
        supply, move and finance produce. This foundation release provides secure individual accounts and
        organisation workspaces; operational modules follow in later phases.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/login"><Button>Sign in</Button></Link>
        <Link href="/register"><Button variant="secondary">Create an account</Button></Link>
      </div>
    </main>
  );
}
