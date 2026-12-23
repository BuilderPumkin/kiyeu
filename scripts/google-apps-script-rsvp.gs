/* global SpreadsheetApp, ContentService, LockService */
/* eslint-disable no-unused-vars */
/**
 * Google Apps Script — Thu thập RSVP & Đồng bộ Sổ Lưu Bút Thiệp Tarot Kỷ Yếu K28
 *
 * HƯỚNG DẪN TRIỂN KHAI THẬT (MIỄN PHÍ — 2 PHÚT):
 * 1. Tạo một Google Sheet mới tại https://sheets.new (đặt tên sheet đầu tiên là "RSVP").
 * 2. Trên thanh menu chọn Extensions -> Apps Script, xóa code cũ và dán toàn bộ file này vào Code.gs -> Ctrl+S để lưu.
 * 3. Chọn Deploy -> New deployment -> Biểu tượng bánh răng -> Web app:
 *    - Description: Thiep Tarot K28 RSVP
 *    - Execute as: Me (Tài khoản Google của bạn)
 *    - Who has access: Anyone (Bất kỳ ai)
 *    Nhấn Deploy -> Authorize access -> Copy "Web app URL" (dạng https://script.google.com/macros/s/.../exec).
 * 4. Dán URL vừa copy vào trường "rsvp.webhookUrl" trong public/data/invitation.json,
 *    lưu lại và chạy `npm run build` (hoặc push lên GitHub Pages).
 */

const SHEET_NAME = 'RSVP';
const HEADERS = ['timestamp', 'name', 'attending', 'guests', 'wish', 'cardRank'];

function getOrCreateSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
    sheet.appendRow(HEADERS);
    sheet.setFrozenRows(1);
  } else if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADERS);
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function jsonResponse(payload) {
  return ContentService
    .createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}

function doGet() {
  const sheet = getOrCreateSheet();
  const rows = sheet.getDataRange().getValues();
  const entries = [];

  const startIdx = Math.max(1, rows.length - 100);
  for (let i = startIdx; i < rows.length; i++) {
    const [timestamp, name, attending, guests, wish, cardRank] = rows[i];
    if (!name) continue;
    entries.push({
      timestamp: String(timestamp || ''),
      name: String(name).trim(),
      attending: String(attending || 'yes'),
      guests: Math.max(1, Math.min(10, Number(guests) || 1)),
      wish: String(wish || '').trim(),
      cardRank: String(cardRank || 'K28'),
    });
  }

  entries.reverse();
  return jsonResponse({ ok: true, count: entries.length, entries });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);
    const raw = (e && e.postData && e.postData.contents) ? e.postData.contents : '{}';
    const data = JSON.parse(raw);

    const name = String(data.name || '').trim().slice(0, 100);
    if (!name) {
      return jsonResponse({ ok: false, error: 'Missing guest name' });
    }

    const allowedStatus = { yes: true, maybe: true, no: true };
    const attending = allowedStatus[data.attending] ? data.attending : 'yes';
    const guests = Math.max(1, Math.min(10, Math.round(Number(data.guests) || 1)));
    const wish = String(data.wish || '').trim().slice(0, 500);
    const cardRank = String(data.cardRank || 'K28').trim().slice(0, 24);
    const timestamp = data.timestamp ? String(data.timestamp).slice(0, 40) : new Date().toISOString();

    const sheet = getOrCreateSheet();
    const lastRow = sheet.getLastRow();

    // Prevent accidental double-click duplicate within 60 seconds
    if (lastRow >= 2) {
      const checkStart = Math.max(2, lastRow - 4);
      const recent = sheet.getRange(checkStart, 1, lastRow - checkStart + 1, 5).getValues();
      const nowMs = Date.now();
      const dup = recent.some((r) => {
        const prevTs = Date.parse(String(r[0] || ''));
        const sameName = String(r[1] || '').trim().toLowerCase() === name.toLowerCase();
        const sameWish = String(r[4] || '').trim() === wish;
        return sameName && sameWish && !Number.isNaN(prevTs) && Math.abs(nowMs - prevTs) < 60000;
      });
      if (dup) {
        return jsonResponse({
          ok: true,
          deduplicated: true,
          entry: { timestamp, name, attending, guests, wish, cardRank },
        });
      }
    }

    sheet.appendRow([timestamp, name, attending, guests, wish, cardRank]);

    return jsonResponse({
      ok: true,
      entry: { timestamp, name, attending, guests, wish, cardRank },
    });
  } catch (err) {
    return jsonResponse({ ok: false, error: String(err) });
  } finally {
    try {
      lock.releaseLock();
    } catch {}
  }
}
