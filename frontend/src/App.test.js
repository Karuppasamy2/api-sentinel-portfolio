import { render, screen } from '@testing-library/react';
import App from './App';

test('renders API Sentinel portfolio dashboard', () => {
  render(<App />);
  expect(screen.getByText(/Defensive API Review Console/i)).toBeInTheDocument();
});
