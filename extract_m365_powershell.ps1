# Microsoft 365 Email Domain Extractor using PowerShell
# This script extracts all email domains from Microsoft 365 using Exchange Online PowerShell

param(
    [Parameter(Mandatory=$false)]
    [string]$Username = "awais@wowoutreachbloom.com",
    
    [Parameter(Mandatory=$false)]
    [string]$Password = "70izJm7-zLWD",
    
    [Parameter(Mandatory=$false)]
    [int]$DaysBack = 7,
    
    [Parameter(Mandatory=$false)]
    [string]$OutputPath = "."
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Microsoft 365 Email Domain Extractor - PowerShell Version" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Function to extract domain from email
function Get-EmailDomain {
    param([string]$Email)
    if ($Email -match "@(.+)$") {
        return $matches[1].ToLower()
    }
    return $null
}

try {
    # Check if Exchange Online module is installed
    Write-Host "`nChecking for Exchange Online Management module..." -ForegroundColor Yellow
    
    if (!(Get-Module -ListAvailable -Name ExchangeOnlineManagement)) {
        Write-Host "Exchange Online Management module not found. Installing..." -ForegroundColor Yellow
        Install-Module -Name ExchangeOnlineManagement -Force -AllowClobber -Scope CurrentUser
    }
    
    # Import the module
    Import-Module ExchangeOnlineManagement -ErrorAction Stop
    
    # Create secure password
    $SecurePassword = ConvertTo-SecureString $Password -AsPlainText -Force
    $Credential = New-Object System.Management.Automation.PSCredential($Username, $SecurePassword)
    
    # Connect to Exchange Online
    Write-Host "`nConnecting to Exchange Online..." -ForegroundColor Yellow
    Connect-ExchangeOnline -Credential $Credential -ShowBanner:$false
    
    Write-Host "Connected successfully!" -ForegroundColor Green
    
    # Calculate date range
    $StartDate = (Get-Date).AddDays(-$DaysBack)
    $EndDate = Get-Date
    
    Write-Host "`nFetching message trace from $($StartDate.ToString('yyyy-MM-dd')) to $($EndDate.ToString('yyyy-MM-dd'))..." -ForegroundColor Yellow
    Write-Host "This may take several minutes for large volumes..." -ForegroundColor Yellow
    
    # Initialize domain tracking
    $SentDomains = @{}
    $ReceivedDomains = @{}
    $OrgDomain = $Username.Split('@')[1].ToLower()
    
    # Get message trace (limited to 1000 results in this example)
    # For production, you might need to use Start-HistoricalSearch for larger datasets
    $Messages = Get-MessageTrace -StartDate $StartDate -EndDate $EndDate -PageSize 1000
    
    if ($Messages) {
        Write-Host "Processing $($Messages.Count) messages..." -ForegroundColor Yellow
        
        foreach ($Message in $Messages) {
            # Process sender domain (received emails)
            $SenderDomain = Get-EmailDomain -Email $Message.SenderAddress
            if ($SenderDomain -and $SenderDomain -ne $OrgDomain) {
                if ($ReceivedDomains.ContainsKey($SenderDomain)) {
                    $ReceivedDomains[$SenderDomain]++
                } else {
                    $ReceivedDomains[$SenderDomain] = 1
                }
            }
            
            # Process recipient domain (sent emails)
            $RecipientDomain = Get-EmailDomain -Email $Message.RecipientAddress
            if ($RecipientDomain -and $RecipientDomain -ne $OrgDomain) {
                if ($SentDomains.ContainsKey($RecipientDomain)) {
                    $SentDomains[$RecipientDomain]++
                } else {
                    $SentDomains[$RecipientDomain] = 1
                }
            }
        }
        
        # Sort domains by count
        $SortedSentDomains = $SentDomains.GetEnumerator() | Sort-Object -Property Value -Descending
        $SortedReceivedDomains = $ReceivedDomains.GetEnumerator() | Sort-Object -Property Value -Descending
        
        # Display summary
        Write-Host "`n============================================================" -ForegroundColor Cyan
        Write-Host "EXTRACTION SUMMARY" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        
        Write-Host "`nTop 20 Domains You Send To:" -ForegroundColor Green
        Write-Host "----------------------------------------" -ForegroundColor Gray
        $SortedSentDomains | Select-Object -First 20 | ForEach-Object {
            Write-Host "  $($_.Key): $($_.Value) emails"
        }
        
        Write-Host "`nTop 20 Domains Sending To You:" -ForegroundColor Green
        Write-Host "----------------------------------------" -ForegroundColor Gray
        $SortedReceivedDomains | Select-Object -First 20 | ForEach-Object {
            Write-Host "  $($_.Key): $($_.Value) emails"
        }
        
        # Save to CSV
        $Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $SentFile = Join-Path $OutputPath "sent_domains_$Timestamp.csv"
        $ReceivedFile = Join-Path $OutputPath "received_domains_$Timestamp.csv"
        
        # Export sent domains
        $SortedSentDomains | ForEach-Object {
            [PSCustomObject]@{
                Domain = $_.Key
                EmailCount = $_.Value
            }
        } | Export-Csv -Path $SentFile -NoTypeInformation
        
        # Export received domains
        $SortedReceivedDomains | ForEach-Object {
            [PSCustomObject]@{
                Domain = $_.Key
                EmailCount = $_.Value
            }
        } | Export-Csv -Path $ReceivedFile -NoTypeInformation
        
        Write-Host "`n============================================================" -ForegroundColor Cyan
        Write-Host "Total unique domains you send to: $($SentDomains.Count)" -ForegroundColor Green
        Write-Host "Total unique domains sending to you: $($ReceivedDomains.Count)" -ForegroundColor Green
        Write-Host "============================================================" -ForegroundColor Cyan
        
        Write-Host "`nResults saved to:" -ForegroundColor Yellow
        Write-Host "  - $SentFile" -ForegroundColor White
        Write-Host "  - $ReceivedFile" -ForegroundColor White
        
    } else {
        Write-Host "No messages found in the specified date range." -ForegroundColor Yellow
    }
    
} catch {
    Write-Host "`nError: $_" -ForegroundColor Red
    Write-Host "`nCommon issues:" -ForegroundColor Yellow
    Write-Host "1. MFA is enabled - Use app password or disable MFA temporarily" -ForegroundColor White
    Write-Host "2. Account doesn't have admin privileges" -ForegroundColor White
    Write-Host "3. Exchange Online PowerShell access is blocked" -ForegroundColor White
    Write-Host "4. Password contains special characters that need escaping" -ForegroundColor White
} finally {
    # Disconnect from Exchange Online
    if (Get-ConnectionInformation -ErrorAction SilentlyContinue) {
        Write-Host "`nDisconnecting from Exchange Online..." -ForegroundColor Yellow
        Disconnect-ExchangeOnline -Confirm:$false -ErrorAction SilentlyContinue
    }
}

Write-Host "`nScript completed!" -ForegroundColor Green