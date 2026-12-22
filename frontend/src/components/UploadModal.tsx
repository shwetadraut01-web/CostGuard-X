import React, { useState } from 'react';
import { Upload, X, FileSpreadsheet, Cloud, CheckCircle2, AlertCircle, RotateCcw } from 'lucide-react';
import { api } from '../services/api';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => Promise<void> | void;
}

export const UploadModal: React.FC<UploadModalProps> = ({ isOpen, onClose, onSuccess }) => {
  const [mode, setMode] = useState<'local' | 's3'>('local');
  const [costFile, setCostFile] = useState<File | null>(null);
  const [metricsFile, setMetricsFile] = useState<File | null>(null);
  const [eventsFile, setEventsFile] = useState<File | null>(null);

  const [bucketName, setBucketName] = useState('');
  const [s3Key, setS3Key] = useState('aws_cost_usage.csv');
  const [s3Region, setS3Region] = useState('us-east-1');

  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  if (!isOpen) return null;

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);

    if (mode === 'local') {
      if (!costFile) {
        setErrorMsg('Please select or drag & drop the AWS Cost Usage file (.csv, .parquet, or .xlsx).');
        return;
      }
      const fd = new FormData();
      fd.append('cost_file', costFile);
      if (metricsFile) fd.append('metrics_file', metricsFile);
      if (eventsFile) fd.append('events_file', eventsFile);

      setIsAnalyzing(true);
      setStatusMsg('Analyzing uploaded AWS telemetry...');
      try {
        const res = await api.uploadFiles(fd);
        setStatusMsg(`Success! Processed ${res.rows_processed} rows, found ${res.anomalies_found} anomalies and ${res.waste_found} waste cases.`);
        await onSuccess();
        setTimeout(() => onClose(), 1000);
      } catch (err: any) {
        setErrorMsg(err?.message || 'Upload failed. Ensure local FastAPI backend is running on port 8000.');
      } finally {
        setIsAnalyzing(false);
      }
    } else {
      if (!bucketName.trim()) {
        setErrorMsg('Please enter an S3 bucket name.');
        return;
      }
      setIsAnalyzing(true);
      setStatusMsg('Fetching CUR report from Amazon S3 (IAM Read-Only) & Analyzing...');
      try {
        const res = await api.uploadFromS3(bucketName.trim(), s3Key.trim(), s3Region.trim());
        setStatusMsg(`Success! Loaded from S3: ${res.anomalies_found} anomalies, ${res.waste_found} waste cases.`);
        await onSuccess();
        setTimeout(() => onClose(), 1000);
      } catch (err: any) {
        setErrorMsg(err?.response?.data?.detail || err?.message || 'S3 fetch failed.');
      } finally {
        setIsAnalyzing(false);
      }
    }
  };

  const handleTrySample = async () => {
    setIsAnalyzing(true);
    setErrorMsg(null);
    setStatusMsg('Analyzing built-in 60-day AWS benchmark sample dataset...');
    try {
      await api.resetToSample();
      await onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMsg('Failed to reset sample data.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const renderDropZone = (
    label: string,
    required: boolean,
    file: File | null,
    setFile: (f: File | null) => void,
    inputId: string
  ) => (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const dropped = e.dataTransfer.files?.[0];
        if (dropped) setFile(dropped);
      }}
      className="border-2 border-dashed border-slate-300 hover:border-[#0A66C2] rounded-xl p-4 bg-slate-50/70 transition cursor-pointer"
      onClick={() => document.getElementById(inputId)?.click()}
    >
      <input
        id={inputId}
        type="file"
        accept=".csv,.parquet,.xlsx"
        className="hidden"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <FileSpreadsheet className="h-5 w-5 text-[#0A66C2]" />
          <div>
            <p className="text-xs font-bold text-slate-800">
              {label} {required ? <span className="text-rose-600">*</span> : <span className="text-slate-400">(Optional)</span>}
            </p>
            <p className="text-[11px] text-slate-500">
              {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : 'Drag & drop .csv, .parquet, or .xlsx here or click to browse'}
            </p>
          </div>
        </div>
        {file && <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />}
      </div>
    </div>
  );

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white border border-slate-200 rounded-2xl shadow-xl max-w-lg w-full overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 bg-slate-50">
          <div className="flex items-center space-x-2">
            <Upload className="h-5 w-5 text-[#0A66C2]" />
            <h3 className="text-sm font-bold text-slate-900">Upload AWS Cost Data</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          <div className="flex space-x-2 bg-slate-100 p-1 rounded-lg">
            <button
              type="button"
              onClick={() => setMode('local')}
              className={`flex-1 py-1.5 rounded-md text-xs font-bold transition ${mode === 'local' ? 'bg-white text-[#0A66C2] shadow-xs' : 'text-slate-600'}`}
            >
              Local File Upload
            </button>
            <button
              type="button"
              onClick={() => setMode('s3')}
              className={`flex-1 py-1.5 rounded-md text-xs font-bold transition ${mode === 's3' ? 'bg-white text-[#0A66C2] shadow-xs' : 'text-slate-600'}`}
            >
              Fetch from Amazon S3
            </button>
          </div>

          <form onSubmit={handleUploadSubmit} className="space-y-3">
            {mode === 'local' ? (
              <>
                {renderDropZone('Cost File (aws_cost_usage)', true, costFile, setCostFile, 'cgx-cost-input')}
                {renderDropZone('Metrics File (resource_metrics)', false, metricsFile, setMetricsFile, 'cgx-metrics-input')}
                {renderDropZone('Events File (aws_events)', false, eventsFile, setEventsFile, 'cgx-events-input')}
              </>
            ) : (
              <div className="space-y-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
                <div className="flex items-center space-x-2 text-xs font-bold text-slate-700">
                  <Cloud className="h-4 w-4 text-[#0A66C2]" />
                  <span>IAM Read-Only S3 CUR Fetch</span>
                </div>
                <input
                  type="text"
                  placeholder="S3 Bucket Name (e.g. costguard-x-data-storage)"
                  value={bucketName}
                  onChange={(e) => setBucketName(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    placeholder="Object Key"
                    value={s3Key}
                    onChange={(e) => setS3Key(e.target.value)}
                    className="px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
                  />
                  <input
                    type="text"
                    placeholder="AWS Region"
                    value={s3Region}
                    onChange={(e) => setS3Region(e.target.value)}
                    className="px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
                  />
                </div>
              </div>
            )}

            {statusMsg && (
              <div className="bg-blue-50 border border-blue-200 text-[#0A66C2] text-xs font-semibold px-3 py-2 rounded-lg">
                {statusMsg}
              </div>
            )}

            {errorMsg && (
              <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold px-3 py-2 rounded-lg flex items-center space-x-2">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div className="flex items-center justify-between pt-2 gap-2">
              <button
                type="button"
                onClick={handleTrySample}
                disabled={isAnalyzing}
                className="flex items-center space-x-1.5 px-3 py-2 rounded-lg border border-slate-300 text-xs font-bold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Try With Sample Data</span>
              </button>

              <button
                type="submit"
                disabled={isAnalyzing}
                className="flex items-center space-x-1.5 px-4 py-2 rounded-lg bg-[#0A66C2] hover:bg-[#084e96] text-white text-xs font-bold disabled:opacity-50"
              >
                <Upload className="h-3.5 w-3.5" />
                <span>{isAnalyzing ? 'Analyzing...' : 'Upload & Analyze'}</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
