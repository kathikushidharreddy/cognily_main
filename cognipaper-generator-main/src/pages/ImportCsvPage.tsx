import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Upload, FileText, CheckCircle, AlertCircle } from 'lucide-react';
import { toast } from 'sonner';
import { apiJson } from '@/lib/apiClient';

export default function ImportCsvPage() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{
    source_file_ids: number[];
    questions_created: number;
  } | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile && selectedFile.type === 'text/csv') {
      setFile(selectedFile);
    } else {
      toast.error('Please select a valid CSV file');
      setFile(null);
    }
  };

  const handleImport = async () => {
    if (!file) {
      toast.error('Please select a CSV file first');
      return;
    }

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await apiJson<{
        source_file_ids: number[];
        questions_created: number;
      }>('/api/ingest/csv', 'POST', formData, true);

      setResult(response);
      toast.success(`Successfully imported ${response.questions_created} questions!`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Import failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container animate-fade-in">
      <div>
        <h1 className="page-title">Import Questions from CSV</h1>
        <p className="page-subtitle">
          Upload a CSV file to import questions directly into your question bank
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upload Section */}
        <Card>
          <CardHeader>
            <CardTitle>CSV File Upload</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="csv-file">Select CSV File</Label>
              <Input
                id="csv-file"
                type="file"
                accept=".csv"
                onChange={handleFileChange}
                className="mt-1"
              />
              {file && (
                <p className="text-sm text-muted-foreground mt-1">
                  Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
                </p>
              )}
            </div>

            <div className="p-4 bg-muted rounded-lg">
              <h4 className="font-medium mb-2">Expected CSV Format:</h4>
              <p className="text-sm text-muted-foreground mb-2">
                Your CSV should have these columns:
              </p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• <code>question_text</code> (required) - The question content</li>
                <li>• <code>subject</code> - Subject name</li>
                <li>• <code>unit</code> - Unit/topic name</li>
                <li>• <code>marks</code> - Question marks (number)</li>
                <li>• <code>difficulty</code> - Easy/Medium/Hard</li>
                <li>• <code>bloom_level</code> - L1/L2/L3/L4/L5/L6</li>
                <li>• <code>question_type</code> - MCQ/Short/Long/Essay</li>
              </ul>
            </div>

            <Button
              onClick={handleImport}
              disabled={!file || loading}
              size="lg"
              className="w-full gap-2"
            >
              {loading ? (
                <>Importing...</>
              ) : (
                <>
                  <Upload className="h-4 w-4" />
                  Import Questions
                </>
              )}
            </Button>
          </CardContent>
        </Card>

        {/* Results Section */}
        <Card>
          <CardHeader>
            <CardTitle>Import Results</CardTitle>
          </CardHeader>
          <CardContent>
            {result ? (
              <div className="space-y-4">
                <div className="flex items-center gap-2 text-green-600">
                  <CheckCircle className="h-5 w-5" />
                  <span className="font-medium">Import Successful!</span>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-2xl font-semibold text-primary">
                      {result.questions_created}
                    </p>
                    <p className="text-sm text-muted-foreground">Questions Imported</p>
                  </div>
                  <div className="p-3 bg-muted rounded-lg">
                    <p className="text-2xl font-semibold text-primary">
                      {result.source_file_ids.length}
                    </p>
                    <p className="text-sm text-muted-foreground">Source Files Created</p>
                  </div>
                </div>

                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex items-start gap-2">
                    <AlertCircle className="h-4 w-4 text-blue-600 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-blue-900">AI Cross-Verification</p>
                      <p className="text-xs text-blue-700">
                        Questions have been processed with AI cross-verification for bloom levels and difficulty assessment.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Upload a CSV file to see import results</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}