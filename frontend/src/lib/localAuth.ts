export type LocalAccountRecord = {
  email: string;
  userId: string;
  preferredName: string;
};

const STORAGE_KEY = 'vt_local_accounts';

function readAccounts(): Record<string, LocalAccountRecord> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return {};
    }
    const parsed = JSON.parse(raw) as Record<string, LocalAccountRecord>;
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeAccounts(accounts: Record<string, LocalAccountRecord>) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(accounts));
}

export function saveLocalAccount(record: LocalAccountRecord) {
  const accounts = readAccounts();
  accounts[record.email.toLowerCase()] = record;
  writeAccounts(accounts);
}

export function findLocalAccountByEmail(email: string): LocalAccountRecord | null {
  return readAccounts()[email.toLowerCase()] ?? null;
}
