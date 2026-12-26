#include <stdio.h>

int main()
{
	int n=1,sum=0;
	for(n=1;n<=50;n++)
		sum=sum+2*n-1;
	printf("100以内奇数和为%d",sum);
	return 0; 
}
