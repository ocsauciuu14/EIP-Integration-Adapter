const EIP_CONFIG = {
  adapterUrl: "http://127.0.0.1:8000",
  financeUrl: "http://127.0.0.1:8001",
  samples: {
    academic: {
      contentType: "application/json",
      body: JSON.stringify({
        registrationId: "REG001",
        studentId: "SV001",
        studentName: "Nguyen Van A",
        courseId: "INT1306",
        credit: 3,
        semester: "2026-1",
        email: "sv001@example.com"
      }, null, 2)
    },
    portal: {
      contentType: "application/xml",
      body: `<registration>
  <id>REG001</id>
  <student>
    <code>SV001</code>
    <name>Nguyen Van A</name>
    <email>sv001@example.com</email>
  </student>
  <subject>
    <code>INT1306</code>
    <credits>3</credits>
  </subject>
  <term>2026-1</term>
</registration>`
    },
    legacy: {
      contentType: "text/csv",
      body: `reg_id,msv,ho_ten,mhp,so_tc,hoc_ky,email
REG001,SV001,Nguyen Van A,INT1306,3,2026-1,sv001@example.com`
    }
  },
  testCases: [
    {
      id: "TC01",
      group: "valid",
      name: "Academic JSON",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 200,
      expectedCode: "SUCCESS",
      body: `{"registrationId":"REG001","studentId":"SV001","studentName":"Nguyen Van A","courseId":"INT1306","credit":3,"semester":"2026-1","email":"sv001@example.com"}`
    },
    {
      id: "TC02",
      group: "valid",
      name: "Portal XML",
      source: "portal",
      contentType: "application/xml",
      expectedStatus: 200,
      expectedCode: "SUCCESS",
      body: `<registration><id>REG001</id><student><code>SV001</code><name>Nguyen Van A</name><email>sv001@example.com</email></student><subject><code>INT1306</code><credits>3</credits></subject><term>2026-1</term></registration>`
    },
    {
      id: "TC03",
      group: "valid",
      name: "Legacy CSV",
      source: "legacy",
      contentType: "text/csv",
      expectedStatus: 200,
      expectedCode: "SUCCESS",
      body: "reg_id,msv,ho_ten,mhp,so_tc,hoc_ky,email\nREG001,SV001,Nguyen Van A,INT1306,3,2026-1,sv001@example.com"
    },
    {
      id: "TC04",
      group: "validation",
      name: "Missing Student ID",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 422,
      expectedCode: "MISSING_REQUIRED_FIELD",
      body: `{"registrationId":"REG002","studentId":"","courseId":"INT1306","credit":3,"semester":"2026-1"}`
    },
    {
      id: "TC05",
      group: "validation",
      name: "Tuition Rate Not Found",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 422,
      expectedCode: "RATE_NOT_FOUND",
      body: `{"registrationId":"REG003","studentId":"SV003","courseId":"UNKNOWN999","credit":3,"semester":"2026-1"}`
    },
    {
      id: "TC06",
      group: "validation",
      name: "Invalid JSON",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 400,
      expectedCode: "INVALID_FORMAT",
      body: `{"registrationId": "REG004", INVALID_JSON`
    },
    {
      id: "TC07",
      group: "validation",
      name: "Unsupported Media Type",
      source: "academic",
      contentType: "text/plain",
      expectedStatus: 415,
      expectedCode: "UNSUPPORTED_MEDIA_TYPE",
      body: `REG005|SV005|INT1306|3|2026-1`
    },
    {
      id: "TC08",
      group: "conflict",
      name: "Duplicate Transaction",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 200,
      expectedCode: "SUCCESS",
      body: `{"registrationId":"REG001","studentId":"SV001","studentName":"Nguyen Van A","courseId":"INT1306","credit":3,"semester":"2026-1","email":"sv001@example.com"}`
    },
    {
      id: "TC09",
      group: "conflict",
      name: "Registration Conflict",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 409,
      expectedCode: "REGISTRATION_CONFLICT",
      body: `{"registrationId":"REG001","studentId":"SV001","courseId":"INT1332","credit":4,"semester":"2026-1"}`
    },
    {
      id: "TC10",
      group: "outage",
      name: "Finance Unavailable",
      source: "academic",
      contentType: "application/json",
      expectedStatus: 503,
      expectedCode: "FINANCE_UNAVAILABLE",
      manualNote: "Tắt dịch vụ Finance (cổng 8001) bằng Ctrl+C trước khi chạy kịch bản này.",
      body: `{"registrationId":"REG010","studentId":"SV010","studentName":"Le Van B","courseId":"INT1306","credit":3,"semester":"2026-1","email":"sv010@example.com"}`
    }
  ]
};
