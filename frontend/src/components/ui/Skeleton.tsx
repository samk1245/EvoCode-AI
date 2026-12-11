import React from 'react';

export const SkeletonBlock: React.FC<{ className?: string }> = ({ className = 'h-6 w-full' }) => (
  <div className={`animate-pulse rounded-xl bg-emerald-900/10 dark:bg-emerald-500/10 ${className}`} />
);

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6">
    <SkeletonBlock className="h-44 w-full rounded-2xl" />
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <SkeletonBlock className="h-28" />
      <SkeletonBlock className="h-28" />
      <SkeletonBlock className="h-28" />
      <SkeletonBlock className="h-28" />
    </div>
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <SkeletonBlock className="h-64" />
      <SkeletonBlock className="h-64" />
    </div>
  </div>
);

export const StudioSkeleton: React.FC = () => (
  <div className="space-y-4">
    <SkeletonBlock className="h-24 w-full rounded-2xl" />
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <SkeletonBlock className="h-96 rounded-2xl" />
      <SkeletonBlock className="h-96 rounded-2xl" />
    </div>
  </div>
);
