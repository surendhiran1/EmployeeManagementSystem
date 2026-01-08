import { useState, useEffect } from 'react';
import { Button } from '../ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { DollarSign } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';
import { format } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const PaymentsPage = () => {
  const [payments, setPayments] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentForm, setPaymentForm] = useState({
    user_id: '',
    amount: 0,
    payment_date: new Date().toISOString().split('T')[0],
    payment_method: 'UPI'
  });
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [paymentsRes, usersRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/admin/payments`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }),
        axios.get(`${BACKEND_URL}/api/admin/users`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        })
      ]);

      setPayments(paymentsRes.data);
      setUsers(usersRes.data.filter(u => u.role === 'EMPLOYEE'));
    } catch (error) {
      toast.error('Failed to fetch payments');
    } finally {
      setLoading(false);
    }
  };

  const handlePayment = async (e) => {
    e.preventDefault();
    setProcessing(true);

    try {
      // For simplicity, we'll do manual payment (no Razorpay popup)
      await axios.post(
        `${BACKEND_URL}/api/admin/payments/manual`,
        paymentForm,
        {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );

      toast.success('Payment recorded successfully');
      setShowPaymentModal(false);
      setPaymentForm({
        user_id: '',
        amount: 0,
        payment_date: new Date().toISOString().split('T')[0],
        payment_method: 'UPI'
      });
      fetchData();
    } catch (error) {
      toast.error('Payment failed');
    } finally {
      setProcessing(false);
    }
  };

  const getStatusBadge = (status) => {
    const styles = {
      success: 'bg-green-100 text-green-700 border-green-200',
      pending: 'bg-amber-100 text-amber-700 border-amber-200',
      failed: 'bg-red-100 text-red-700 border-red-200'
    };
    return styles[status] || 'bg-gray-100 text-gray-700';
  };

  const getUserName = (userId) => {
    const user = users.find(u => u.user_id === userId);
    return user ? user.username : userId;
  };

  if (loading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading payments...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fadeIn" data-testid="payments-page">
      <div className="flex items-center justify-between">
        <div className="animate-slideInLeft">
          <h2 className="text-3xl font-bold tracking-tight" style={{fontFamily: 'Manrope'}}>Payments</h2>
          <p className="text-muted-foreground mt-1">Process and track employee payments</p>
        </div>
        <Button onClick={() => setShowPaymentModal(true)} data-testid="make-payment-button" className="animate-slideInRight hover:scale-105 transition-transform">
          <DollarSign className="w-4 h-4 mr-2" />
          Make Payment
        </Button>
      </div>

      <Card className="glass-card animate-slideUp">
        <CardHeader>
          <CardTitle>Payment History</CardTitle>
        </CardHeader>
        <CardContent>
          {payments.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              No payments found
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">USER</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">AMOUNT</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">DATE</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">METHOD</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">STATUS</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((payment) => (
                    <tr key={payment.payment_id} className="border-b border-border/50 hover:bg-muted/50 transition-colors" data-testid={`payment-row-${payment.payment_id}`}>
                      <td className="py-3 px-4 font-medium">{getUserName(payment.user_id)}</td>
                      <td className="py-3 px-4 font-bold">₹{payment.amount.toLocaleString()}</td>
                      <td className="py-3 px-4 text-muted-foreground">
                        {format(new Date(payment.payment_date), 'MMM dd, yyyy')}
                      </td>
                      <td className="py-3 px-4 text-muted-foreground">{payment.payment_method}</td>
                      <td className="py-3 px-4">
                        <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border ${getStatusBadge(payment.payment_status)}`}>
                          {payment.payment_status.toUpperCase()}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Payment Modal */}
      {showPaymentModal && (
        <Dialog open={true} onOpenChange={setShowPaymentModal}>
          <DialogContent data-testid="payment-modal" className="glass-modal animate-scaleIn">
            <DialogHeader>
              <DialogTitle>Make Payment</DialogTitle>
            </DialogHeader>

            <form onSubmit={handlePayment} className="space-y-4">
              <div>
                <Label htmlFor="user">Select Employee</Label>
                <Select
                  value={paymentForm.user_id}
                  onValueChange={(value) => setPaymentForm({ ...paymentForm, user_id: value })}
                >
                  <SelectTrigger data-testid="payment-user-select">
                    <SelectValue placeholder="Select employee" />
                  </SelectTrigger>
                  <SelectContent>
                    {users.map((user) => (
                      <SelectItem key={user.user_id} value={user.user_id}>
                        {user.username} ({user.email})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="amount">Amount (₹)</Label>
                <Input
                  id="amount"
                  type="number"
                  data-testid="payment-amount-input"
                  value={paymentForm.amount}
                  onChange={(e) => setPaymentForm({ ...paymentForm, amount: parseFloat(e.target.value) })}
                  required
                  min="0"
                  step="0.01"
                />
              </div>

              <div>
                <Label htmlFor="date">Payment Date</Label>
                <Input
                  id="date"
                  type="date"
                  data-testid="payment-date-input"
                  value={paymentForm.payment_date}
                  onChange={(e) => setPaymentForm({ ...paymentForm, payment_date: e.target.value })}
                  required
                />
              </div>

              <div>
                <Label htmlFor="method">Payment Method</Label>
                <Select
                  value={paymentForm.payment_method}
                  onValueChange={(value) => setPaymentForm({ ...paymentForm, payment_method: value })}
                >
                  <SelectTrigger data-testid="payment-method-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="UPI">UPI</SelectItem>
                    <SelectItem value="NEFT">NEFT</SelectItem>
                    <SelectItem value="CASH">Cash</SelectItem>
                    <SelectItem value="CHEQUE">Cheque</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <Button type="button" variant="outline" onClick={() => setShowPaymentModal(false)} data-testid="payment-cancel-button">
                  Cancel
                </Button>
                <Button type="submit" disabled={processing || !paymentForm.user_id} data-testid="payment-submit-button">
                  {processing ? 'Processing...' : 'Record Payment'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};

export default PaymentsPage;