import { useQuery } from '@tanstack/react-query'
import { fetchS3Buckets, type S3Bucket } from '../../api/resources'
import { Card, CardHeader } from '../ui/Card'
import { Button } from '../ui/Button'

// ─── Icons ───────────────────────────────────────────────────────────────────

function BucketIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v3H3V5Z"/>
      <path d="M3 8h18v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8Z"/>
      <path d="M10 12h4"/>
    </svg>
  )
}

function EmptyBucketIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{ opacity: 0.5 }}>
      <circle cx="12" cy="12" r="10"/>
      <path d="M8 12h8"/>
    </svg>
  )
}

function RegionIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10"/>
      <path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
    </svg>
  )
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function formatDate(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric',
  })
}

// ─── Single bucket row ────────────────────────────────────────────────────────

function BucketRow({ bucket, index }: { bucket: S3Bucket; index: number }) {
  const isEmpty = bucket.object_count === 0
  return (
    <div
      className="s3-bucket-row"
      style={{
        display: 'grid',
        gridTemplateColumns: '1fr auto',
        alignItems: 'center',
        gap: '12px',
        padding: '14px 0',
        borderBottom: index > 0 ? '1px solid var(--color-border)' : 'none',
        animation: `fadeSlideIn 0.3s ease both`,
        animationDelay: `${index * 60}ms`,
      }}
    >
      {/* Left: icon + name + meta */}
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px', minWidth: 0 }}>
        <div style={{
          width: '36px', height: '36px', borderRadius: '10px', flexShrink: 0,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          background: isEmpty
            ? 'rgba(var(--color-ink-muted-rgb,120,120,120),0.08)'
            : 'linear-gradient(135deg, rgba(99,102,241,0.18), rgba(168,85,247,0.18))',
          color: isEmpty ? 'var(--color-ink-muted)' : '#818cf8',
        }}>
          <BucketIcon />
        </div>
        <div style={{ minWidth: 0 }}>
          <div style={{
            fontWeight: 600, fontSize: '0.875rem',
            color: 'var(--color-ink)',
            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
          }}>
            {bucket.name}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '3px', flexWrap: 'wrap' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '3px', fontSize: '0.72rem', color: 'var(--color-ink-muted)' }}>
              <RegionIcon /> {bucket.region}
            </span>
            <span style={{ fontSize: '0.72rem', color: 'var(--color-ink-muted)', opacity: 0.6 }}>·</span>
            <span style={{ fontSize: '0.72rem', color: 'var(--color-ink-muted)' }}>
              Created {formatDate(bucket.creation_date)}
            </span>
          </div>
        </div>
      </div>

      {/* Right: object count + size badges */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
        <span style={{
          display: 'inline-flex', alignItems: 'center', gap: '4px',
          padding: '3px 10px', borderRadius: '999px', fontSize: '0.72rem', fontWeight: 600,
          background: isEmpty ? 'rgba(120,120,120,0.1)' : 'rgba(99,102,241,0.12)',
          color: isEmpty ? 'var(--color-ink-muted)' : '#818cf8',
          whiteSpace: 'nowrap',
        }}>
          {isEmpty ? <EmptyBucketIcon /> : null}
          {bucket.object_count.toLocaleString()} {bucket.object_count === 1 ? 'object' : 'objects'}
        </span>
        <span style={{
          padding: '3px 10px', borderRadius: '999px', fontSize: '0.72rem', fontWeight: 500,
          background: 'rgba(120,120,120,0.08)',
          color: 'var(--color-ink-muted)',
          whiteSpace: 'nowrap',
        }}>
          {bucket.total_size_human}
        </span>
      </div>
    </div>
  )
}

// ─── Main panel ───────────────────────────────────────────────────────────────

export function S3BucketsPanel() {
  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['aws', 's3-buckets'],
    queryFn: fetchS3Buckets,
    staleTime: 60_000,
    retry: 1,
  })

  return (
    <Card padding={false}>
      <style>{`
        @keyframes fadeSlideIn {
          from { opacity: 0; transform: translateY(6px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>

      <div style={{ padding: '20px 20px 0' }}>
        <CardHeader
          title="S3 Buckets"
          description="Live scan of your AWS S3 buckets — including empty ones"
          action={
            <Button
              variant="ghost"
              onClick={() => void refetch()}
              disabled={isFetching}
              style={{ fontSize: '0.78rem' }}
            >
              {isFetching ? 'Scanning…' : '↻ Scan'}
            </Button>
          }
        />
      </div>

      <div style={{ padding: '0 20px 20px' }}>
        {/* Loading skeleton */}
        {isLoading && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '16px' }}>
            {[1, 2].map((i) => (
              <div key={i} style={{
                height: '52px', borderRadius: '10px',
                background: 'linear-gradient(90deg, var(--color-border) 25%, rgba(0,0,0,0.03) 50%, var(--color-border) 75%)',
                backgroundSize: '200% 100%',
                animation: 'shimmer 1.4s infinite',
              }} />
            ))}
          </div>
        )}

        {/* Error state */}
        {isError && (
          <div style={{
            marginTop: '16px', padding: '14px 16px', borderRadius: '10px',
            background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.2)',
            color: '#f87171', fontSize: '0.82rem',
          }}>
            <strong>Scan failed:</strong>{' '}
            {error instanceof Error ? error.message : 'Could not reach the backend.'}
          </div>
        )}

        {/* API-level error (credentials / AWS disabled) */}
        {data && !data.success && (
          <div style={{
            marginTop: '16px', padding: '14px 16px', borderRadius: '10px',
            background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.2)',
            color: '#fbbf24', fontSize: '0.82rem',
          }}>
            <strong>⚠ AWS Error:</strong> {data.error}
          </div>
        )}

        {/* Success: no buckets */}
        {data?.success && data.buckets.length === 0 && (
          <div style={{
            marginTop: '20px', textAlign: 'center', padding: '32px 16px',
            color: 'var(--color-ink-muted)', fontSize: '0.85rem',
          }}>
            <div style={{ fontSize: '2rem', marginBottom: '8px' }}>🪣</div>
            No S3 buckets found in <strong>{data.region_scanned}</strong>.
            <br />
            <span style={{ fontSize: '0.78rem', opacity: 0.7 }}>
              Create a bucket in the AWS Console and click Scan.
            </span>
          </div>
        )}

        {/* Success: bucket list */}
        {data?.success && data.buckets.length > 0 && (
          <>
            {/* Summary bar */}
            <div style={{
              display: 'flex', alignItems: 'center', gap: '16px',
              marginTop: '16px', marginBottom: '4px',
              padding: '10px 14px', borderRadius: '10px',
              background: 'linear-gradient(135deg, rgba(99,102,241,0.08), rgba(168,85,247,0.06))',
              border: '1px solid rgba(99,102,241,0.15)',
              fontSize: '0.8rem',
            }}>
              <span style={{ color: '#818cf8', fontWeight: 700, fontSize: '1.1rem' }}>
                {data.total_buckets}
              </span>
              <span style={{ color: 'var(--color-ink-muted)' }}>
                {data.total_buckets === 1 ? 'bucket' : 'buckets'} in{' '}
                <strong style={{ color: 'var(--color-ink)' }}>{data.region_scanned}</strong>
              </span>
              <span style={{ marginLeft: 'auto', color: 'var(--color-ink-muted)', fontSize: '0.72rem' }}>
                {data.buckets.filter(b => b.object_count > 0).length} non-empty ·{' '}
                {data.buckets.filter(b => b.object_count === 0).length} empty
              </span>
            </div>

            {/* Bucket rows */}
            {data.buckets.map((bucket, i) => (
              <BucketRow key={bucket.name} bucket={bucket} index={i} />
            ))}
          </>
        )}
      </div>
    </Card>
  )
}
