import { useState, useEffect } from 'react';
import { Button } from '../ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Download, TrendingUp, TrendingDown } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import axios from 'axios';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const ReportsPage = () => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exportDates, setExportDates] = useState({
    start_date: '',
    end_date: ''
  });
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    fetchSummary();
  }, []);

  const fetchSummary = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/admin/reports/summary`, {
        withCredentials: true,
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setSummary(response.data);
    } catch (error) {
      toast.error('Failed to fetch reports');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async () => {
    if (!exportDates.start_date || !exportDates.end_date) {
      toast.error('Please select both start and end dates');
      return;
    }

    setExporting(true);
    try {
      const response = await axios.get(
        `${BACKEND_URL}/api/admin/reports/export?start_date=${exportDates.start_date}&end_date=${exportDates.end_date}`,
        {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
          responseType: 'blob'
        }
      );

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `payments_report_${exportDates.start_date}_to_${exportDates.end_date}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();

      toast.success('Report exported successfully');
    } catch (error) {
      toast.error('Failed to export report');
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading reports...</p>
      </div>
    );
  }

  const pieData = summary ? [
    { name: 'Paid', value: summary.total_paid, color: '#10b981' },
    { name: 'Pending', value: summary.total_pending, color: '#f59e0b' }
  ] : [];

  const barData = summary ? [
    { name: 'Paid', amount: summary.total_paid },
    { name: 'Pending', amount: summary.total_pending },
    { name: 'Total', amount: summary.total_earnings }
  ] : [];

  return (
    <div className="space-y-6 animate-fadeIn" data-testid="reports-page">
      <div className="animate-slideInLeft">
        <h2 className="text-3xl font-bold tracking-tight" style={{fontFamily: 'Manrope'}}>Reports & Analytics</h2>
        <p className="text-muted-foreground mt-1">View payment summaries and export reports</p>
      </div>

      {summary && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="glass-card hover:shadow-lg hover:scale-105 transition-all duration-300 animate-slideUp" data-testid="report-total-paid">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-1">Total Paid</p>
                    <h3 className="text-2xl font-bold text-green-600" style={{fontFamily: 'Manrope'}}>
                      ₹{summary.total_paid.toLocaleString()}
                    </h3>
                  </div>
                  <div className="p-3 rounded-xl bg-green-50">
                    <TrendingUp className="w-6 h-6 text-green-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card hover:shadow-lg hover:scale-105 transition-all duration-300 animate-slideUp" style={{animationDelay: '100ms'}} data-testid="report-total-pending">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-1">Total Pending</p>
                    <h3 className="text-2xl font-bold text-amber-600" style={{fontFamily: 'Manrope'}}>
                      ₹{summary.total_pending.toLocaleString()}
                    </h3>
                  </div>
                  <div className="p-3 rounded-xl bg-amber-50">
                    <TrendingDown className="w-6 h-6 text-amber-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card hover:shadow-lg hover:scale-105 transition-all duration-300 animate-slideUp" style={{animationDelay: '200ms'}} data-testid="report-total-earnings">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-1">Total Earnings</p>
                    <h3 className="text-2xl font-bold text-blue-600" style={{fontFamily: 'Manrope'}}>
                      ₹{summary.total_earnings.toLocaleString()}
                    </h3>
                  </div>
                  <div className="p-3 rounded-xl bg-blue-50">
                    <TrendingUp className="w-6 h-6 text-blue-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="glass-card animate-slideUp" style={{animationDelay: '300ms'}}>
              <CardHeader>
                <CardTitle>Payment Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={pieData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                      outerRadius={100}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {pieData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => `₹${value.toLocaleString()}`} />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="glass-card animate-slideUp" style={{animationDelay: '400ms'}}>
              <CardHeader>
                <CardTitle>Payment Overview</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={barData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip formatter={(value) => `₹${value.toLocaleString()}`} />
                    <Bar dataKey="amount" fill="#0f172a" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Export Section */}
          <Card className="glass-card animate-slideUp" style={{animationDelay: '500ms'}}>
            <CardHeader>
              <CardTitle>Export Reports</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col md:flex-row gap-4 items-end">
                <div className="flex-1">
                  <Label htmlFor="start_date">Start Date</Label>
                  <Input
                    id="start_date"
                    type="date"
                    data-testid="export-start-date"
                    value={exportDates.start_date}
                    onChange={(e) => setExportDates({ ...exportDates, start_date: e.target.value })}
                  />
                </div>
                <div className="flex-1">
                  <Label htmlFor="end_date">End Date</Label>
                  <Input
                    id="end_date"
                    type="date"
                    data-testid="export-end-date"
                    value={exportDates.end_date}
                    onChange={(e) => setExportDates({ ...exportDates, end_date: e.target.value })}
                  />
                </div>
                <Button onClick={handleExport} disabled={exporting} data-testid="export-button" className="hover:scale-105 transition-transform">
                  <Download className="w-4 h-4 mr-2" />
                  {exporting ? 'Exporting...' : 'Export CSV'}
                </Button>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};

export default ReportsPage;