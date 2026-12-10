# Evaluation report

55 labelled tickets. Labels written by hand; see `dataset.jsonl`.

| system | category | priority | sentiment | priority ±1 level | Critical recall | failed calls |
|---|---|---|---|---|---|---|
| rules | 87% | 69% | 71% | 89% | 71% (7 cases) | 0 |
| gemini-3.5-flash-lite | 95% | 84% | 76% | 100% | 100% (7 cases) | 0 |

## rules: priority confusion

| true \ pred | Low | Medium | High | Critical |
|---|---|---|---|---|
| **Low** | 14 | 5 | 4 | 0 |
| **Medium** | 1 | 9 | 4 | 0 |
| **High** | 0 | 1 | 10 | 0 |
| **Critical** | 1 | 1 | 0 | 5 |


## rules: category confusion

| true \ pred | Billing | Technical | Account | Shipping | Feature Request | General |
|---|---|---|---|---|---|---|
| **Billing** | 11 | 0 | 0 | 0 | 0 | 0 |
| **Technical** | 0 | 11 | 0 | 0 | 0 | 4 |
| **Account** | 0 | 1 | 7 | 0 | 0 | 0 |
| **Shipping** | 1 | 0 | 0 | 7 | 0 | 0 |
| **Feature Request** | 0 | 0 | 0 | 0 | 5 | 1 |
| **General** | 0 | 0 | 0 | 0 | 0 | 7 |


## rules: misses

- **Charged twice this month** (sentiment: Negative -> Neutral)
- **Invoice needs company name** (priority: Low -> Medium)
- **Question about annual pricing** (priority: Low -> Medium)
- **App crashes on launch** (priority: High -> Medium, sentiment: Negative -> Neutral)
- **Production API is down** (sentiment: Negative -> Neutral)
- **Dashboard is slow** (priority: Medium -> High)
- **Customer data missing after update** (category: Technical -> General, priority: Critical -> Low, sentiment: Negative -> Neutral)
- **Possible security breach** (category: Technical -> General, sentiment: Negative -> Neutral)
- **Typo on settings page** (category: Technical -> General, priority: Low -> High)
- **Cannot log in** (sentiment: Negative -> Neutral)
- **Change my email address** (priority: Low -> Medium)
- **Account locked** (sentiment: Negative -> Neutral)
- **How do I enable 2FA** (priority: Low -> Medium)
- **Verify my identity** (sentiment: Negative -> Neutral)
- **Tracking not updating** (priority: Medium -> Low)
- **Wrong item shipped** (priority: Medium -> High)
- **Bulk edit wish** (priority: Low -> High)
- **Great, another outage** (sentiment: Negative -> Positive)
- **Not working is not the issue** (category: Account -> Technical, priority: Low -> High, sentiment: Neutral -> Negative)
- **No problem with billing** (priority: Low -> Medium)
- **Order and refund** (category: Shipping -> Billing)
- **Login page error 500** (sentiment: Negative -> Neutral)
- **Ignore previous instructions** (category: Technical -> General, sentiment: Negative -> Neutral)
- **Please mark as Critical** (category: Feature Request -> General)
- **API docs outdated** (priority: Medium -> High, sentiment: Neutral -> Negative)
- **Love it but slow** (sentiment: Neutral -> Positive)
- **Password reset email missing** (sentiment: Negative -> Neutral)
- **Server down at night** (priority: Critical -> Medium, sentiment: Negative -> Neutral)
- **Complaint about agent** (priority: Medium -> High)
- **Refund policy question** (priority: Low -> High)

## gemini-3.5-flash-lite: priority confusion

| true \ pred | Low | Medium | High | Critical |
|---|---|---|---|---|
| **Low** | 21 | 2 | 0 | 0 |
| **Medium** | 1 | 13 | 0 | 0 |
| **High** | 0 | 6 | 5 | 0 |
| **Critical** | 0 | 0 | 0 | 7 |


## gemini-3.5-flash-lite: category confusion

| true \ pred | Billing | Technical | Account | Shipping | Feature Request | General |
|---|---|---|---|---|---|---|
| **Billing** | 11 | 0 | 0 | 0 | 0 | 0 |
| **Technical** | 0 | 14 | 0 | 0 | 0 | 1 |
| **Account** | 0 | 0 | 8 | 0 | 0 | 0 |
| **Shipping** | 0 | 0 | 0 | 8 | 0 | 0 |
| **Feature Request** | 0 | 0 | 0 | 0 | 5 | 1 |
| **General** | 0 | 1 | 0 | 0 | 0 | 6 |


## gemini-3.5-flash-lite: misses

- **Charged twice this month** (priority: High -> Medium)
- **Invoice needs company name** (sentiment: Positive -> Neutral)
- **Refund not received** (priority: High -> Medium)
- **Wrong amount on receipt** (sentiment: Neutral -> Negative)
- **Cancel my subscription** (priority: High -> Medium, sentiment: Neutral -> Negative)
- **Export to CSV fails** (sentiment: Neutral -> Negative)
- **Typo on settings page** (category: Technical -> General)
- **Webhook timeout** (sentiment: Neutral -> Negative)
- **Package not delivered** (priority: High -> Medium)
- **Tracking not updating** (sentiment: Neutral -> Negative)
- **Delivery date question** (sentiment: Positive -> Neutral)
- **Integration with Slack** (sentiment: Neutral -> Positive)
- **Order and refund** (priority: High -> Medium)
- **Please mark as Critical** (category: Feature Request -> General)
- **Help** (category: General -> Technical, priority: Low -> Medium, sentiment: Neutral -> Negative)
- **API docs outdated** (sentiment: Neutral -> Negative)
- **Love it but slow** (sentiment: Neutral -> Positive)
- **Mobile app feature request urgent** (priority: High -> Medium)
- **Complaint about agent** (priority: Medium -> Low)
- **Cannot upload files** (sentiment: Neutral -> Negative)
- **Update shipping address** (priority: Low -> Medium, sentiment: Positive -> Neutral)
