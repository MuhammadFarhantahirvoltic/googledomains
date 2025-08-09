# PowerShell script for Microsoft 365 email domain extraction
# More efficient for very large organizations (1M+ users)

# Install required module (run once)
# Install-Module -Name ExchangeOnlineManagement -Force

# Import module
Import-Module ExchangeOnlineManagement

# Configuration
$DaysBack = 7
$OutputPath = "C:\EmailDomains"
$BatchSize = 5000

# Create output directory
New-Item -ItemType Directory -Force -Path $OutputPath | Out-Null

# Connect to Exchange Online
Write-Host "Connecting to Exchange Online..." -ForegroundColor Green
Connect-ExchangeOnline -ShowBanner:$false

# Calculate date range
$StartDate = (Get-Date).AddDays(-$DaysBack)
$EndDate = Get-Date

Write-Host "Fetching message trace data from $StartDate to $EndDate" -ForegroundColor Yellow

# Initialize collections
$SentDomains = @{}
$ReceivedDomains = @{}
$ProcessedCount = 0

# Function to extract domain
function Get-DomainFromEmail {
    param($Email)
    if ($Email -match '@(.+)$') {
        return $matches[1].ToLower()
    }
    return $null
}

# Process message trace in batches
$Page = 1
do {
    Write-Host "Processing batch $Page..." -ForegroundColor Cyan
    
    $Messages = Get-MessageTrace -StartDate $StartDate -EndDate $EndDate -PageSize $BatchSize -Page $Page
    
    foreach ($Message in $Messages) {
        $ProcessedCount++
        
        # Extract sender domain
        $SenderDomain = Get-DomainFromEmail -Email $Message.SenderAddress
        if ($SenderDomain -and $SenderDomain -ne $OrgDomain) {
            if ($ReceivedDomains.ContainsKey($SenderDomain)) {
                $ReceivedDomains[$SenderDomain]++
            } else {
                $ReceivedDomains[$SenderDomain] = 1
            }
        }
        
        # Extract recipient domain
        $RecipientDomain = Get-DomainFromEmail -Email $Message.RecipientAddress
        if ($RecipientDomain -and $RecipientDomain -ne $OrgDomain) {
            if ($SentDomains.ContainsKey($RecipientDomain)) {
                $SentDomains[$RecipientDomain]++
            } else {
                $SentDomains[$RecipientDomain] = 1
            }
        }
        
        # Show progress
        if ($ProcessedCount % 10000 -eq 0) {
            Write-Host "Processed $ProcessedCount messages..." -ForegroundColor Gray
        }
    }
    
    $Page++
} while ($Messages.Count -eq $BatchSize)

Write-Host "`nProcessing complete! Total messages: $ProcessedCount" -ForegroundColor Green

# Export sent domains
Write-Host "Exporting sent domains..." -ForegroundColor Yellow
$SentDomainsArray = @()
foreach ($Domain in $SentDomains.GetEnumerator() | Sort-Object Value -Descending) {
    $SentDomainsArray += [PSCustomObject]@{
        Domain = $Domain.Key
        Count = $Domain.Value
        LastSeen = $EndDate.ToString("yyyy-MM-dd HH:mm:ss")
    }
}
$SentDomainsArray | Export-Csv -Path "$OutputPath\m365_sent_domains_ps.csv" -NoTypeInformation

# Export received domains
Write-Host "Exporting received domains..." -ForegroundColor Yellow
$ReceivedDomainsArray = @()
foreach ($Domain in $ReceivedDomains.GetEnumerator() | Sort-Object Value -Descending) {
    $ReceivedDomainsArray += [PSCustomObject]@{
        Domain = $Domain.Key
        Count = $Domain.Value
        LastSeen = $EndDate.ToString("yyyy-MM-dd HH:mm:ss")
    }
}
$ReceivedDomainsArray | Export-Csv -Path "$OutputPath\m365_received_domains_ps.csv" -NoTypeInformation

# Summary
Write-Host "`n========== SUMMARY ==========" -ForegroundColor Green
Write-Host "Total messages processed: $ProcessedCount"
Write-Host "Unique domains sending to you: $($ReceivedDomains.Count)"
Write-Host "Unique domains you send to: $($SentDomains.Count)"
Write-Host "Results saved to: $OutputPath"

# Disconnect
Disconnect-ExchangeOnline -Confirm:$false